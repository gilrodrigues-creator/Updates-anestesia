#!/usr/bin/env python3
"""
Gera os episódios diários de dois podcasts separados:
  - "Updates em Anestesia" (pasta "Updates em Anestesia", feed docs/feed.xml)
  - "Notícias do Dia"      (pasta "News by Claude",       feed docs/noticias.xml)

1. Procura no Google Drive os guiões do dia, com títulos "AAAA-MM-DD — ...".
2. Extrai as falas da Ana e do Rui.
3. Converte cada guião num MP3 com o Azure Speech (vozes de português europeu).
4. Publica cada MP3 como "release" no GitHub e atualiza o feed RSS respetivo.
O tema de anestesia tem prioridade no limite mensal de caracteres; se faltar margem,
corta-se primeiro nas notícias.

Variáveis de ambiente:
  AZURE_SPEECH_KEY, AZURE_SPEECH_REGION   chave e região do recurso Azure Speech
  GOOGLE_SA_JSON                           conteúdo JSON da conta de serviço Google
  DRIVE_FOLDER_ID                          ID da pasta "Updates em Anestesia"
  NEWS_FOLDER_ID                           ID da pasta "News by Claude" (opcional)
  PODCAST_EMAIL                            opcional; só é publicado no feed se PUBLICAR_EMAIL=1
  GITHUB_REPOSITORY                        "utilizador/repositorio" (definido pelo GitHub)
  DATA_EPISODIO                            opcional, AAAA-MM-DD (por omissão: hoje em Lisboa)
  VOZ_ANA, VOZ_RUI                         opcionais (por omissão Raquel e Duarte)
  VELOCIDADE_ANA, VELOCIDADE_RUI           opcionais (por omissão "+10%" e "0%")
  MODO_TESTE=1                             não chama Azure/Drive/GitHub (usa ficheiros locais)
"""
import datetime as dt
import email.utils
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"
MAX_EPISODIOS_FEED = 60

PODCASTS = {
    "anestesia": {
        "titulo": "Updates em Anestesia",
        "descricao": ("Episódios diários (de segunda a sexta) sobre evidência e guidelines em "
                      "anestesiologia, em diálogo entre a Ana e o Rui. Guiões e vozes gerados "
                      "por IA; não substituem a leitura das fontes."),
        "tag": "ep-",
        "mp3": "updates-anestesia-{data}.mp3",
        "json": RAIZ / "episodios.json",
        "feed": "feed.xml",
        "capa": "cover.jpg",
        "categoria": ("Health & Fitness", "Medicine"),
        "pasta_env": "DRIVE_FOLDER_ID",
        "min_falas": 10,
    },
    "noticias": {
        "titulo": "Notícias do Dia",
        "descricao": ("Apanhado diário (de segunda a sexta) das notícias de Portugal e do mundo, "
                      "do desporto e do ténis, em diálogo entre a Ana e o Rui. Guiões e vozes "
                      "gerados por IA a partir de órgãos de comunicação social credíveis."),
        "tag": "news-",
        "mp3": "noticias-{data}.mp3",
        "json": RAIZ / "noticias.json",
        "feed": "noticias.xml",
        "capa": "noticias-cover.jpg",
        "categoria": ("News", "Daily News"),
        "pasta_env": "NEWS_FOLDER_ID",
        "min_falas": 6,
    },
}

VOZ_ANA = os.environ.get("VOZ_ANA") or "pt-PT-RaquelNeural"
VOZ_RUI = os.environ.get("VOZ_RUI") or "pt-PT-DuarteNeural"
VELOCIDADE = {
    "Ana": os.environ.get("VELOCIDADE_ANA") or "+10%",
    "Rui": os.environ.get("VELOCIDADE_RUI") or "0%",
}
MODO_TESTE = os.environ.get("MODO_TESTE") == "1"
LIMITE_MENSAL = int(os.environ.get("LIMITE_MENSAL") or 490000)


def log(msg):
    print(msg, flush=True)


def caracteres(falas):
    return sum(len(t) for _, t in falas)


def cortar_noticias(falas_news, limite):
    """Se as notícias não couberem no limite, corta falas a partir do fim,
    mantendo a última (a despedida). A anestesia nunca é cortada."""
    if caracteres(falas_news) <= limite:
        return falas_news
    if not falas_news:
        return []
    transicao = falas_news[-1]
    resto = limite - len(transicao[1])
    mantidas = []
    for f in falas_news[:-1]:
        if len(f[1]) > resto:
            break
        mantidas.append(f)
        resto -= len(f[1])
    if len(mantidas) < 4:
        log("Margem insuficiente para as notícias este mês: hoje não há episódio de notícias.")
        return []
    log(f"Notícias cortadas para caber no limite mensal: {len(mantidas) + 1} de {len(falas_news)} falas.")
    return mantidas + [transicao]


# ---------------------------------------------------------------- Google Drive
_DRIVE = None


def _drive():
    global _DRIVE
    if _DRIVE is None:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        info = json.loads(os.environ["GOOGLE_SA_JSON"])
        cred = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/drive.readonly"])
        _DRIVE = build("drive", "v3", credentials=cred, cache_discovery=False)
    return _DRIVE


def obter_guiao_html(pasta, data_str, sufixo_teste=""):
    """Devolve (titulo, html) do Google Doc da pasta cujo título começa pela data."""
    if MODO_TESTE:
        p = RAIZ / "teste" / f"{data_str}{sufixo_teste}.html"
        return (f"{data_str} — Teste{sufixo_teste}", p.read_text(encoding="utf-8")) if p.exists() else (None, None)

    drive = _drive()
    q = (f"'{pasta}' in parents and trashed = false and "
         f"mimeType = 'application/vnd.google-apps.document' and name contains '{data_str}'")
    res = drive.files().list(q=q, fields="files(id,name,createdTime)",
                             orderBy="createdTime desc").execute()
    ficheiros = [f for f in res.get("files", []) if f["name"].startswith(data_str)]
    if not ficheiros:
        return None, None
    f = ficheiros[0]
    conteudo = drive.files().export(fileId=f["id"], mimeType="text/html").execute()
    return f["name"], conteudo.decode("utf-8")


def extrair(html_doc):
    """Devolve (falas, area, pontos_chave). falas = [(orador, texto), ...]."""
    sopa = BeautifulSoup(html_doc, "html.parser")
    falas, pontos, area = [], [], ""
    em_pontos = False
    for el in sopa.find_all(["h1", "h2", "h3", "p"]):
        txt = " ".join(el.get_text(" ", strip=True).split())
        if not txt:
            continue
        if el.name in ("h2", "h3"):
            em_pontos = txt.lower().startswith("pontos-chave")
            continue
        if el.name == "h1":
            continue
        m = re.match(r"^(Ana|Rui)\s*:\s*(.+)$", txt)
        if m:
            falas.append((m.group(1), m.group(2)))
        elif em_pontos:
            pontos.append(txt)
        elif not falas and not area:
            area = txt
    return falas, area, pontos


# ---------------------------------------------------------------- Azure TTS
def blocos_ssml(falas, max_chars=3500, max_vozes=40):
    bloco, n = [], 0
    for orador, texto in falas:
        if bloco and (n + len(texto) > max_chars or len(bloco) >= max_vozes):
            yield bloco
            bloco, n = [], 0
        bloco.append((orador, texto))
        n += len(texto)
    if bloco:
        yield bloco


def ssml(bloco):
    partes = []
    for orador, texto in bloco:
        voz = VOZ_ANA if orador == "Ana" else VOZ_RUI
        txt = html.escape(texto, quote=False)
        vel = VELOCIDADE.get(orador, "0%")
        if vel not in ("", "0%", "+0%"):
            txt = f'<prosody rate="{vel}">{txt}</prosody>'
        partes.append(f'<voice name="{voz}">{txt}<break time="350ms"/></voice>')
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            'xml:lang="pt-PT">' + "".join(partes) + "</speak>")


def sintetizar(bloco, destino):
    if MODO_TESTE:
        seg = max(1, sum(len(t) for _, t in bloco) // 15)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        "anullsrc=r=24000:cl=mono", "-t", str(seg), "-b:a", "96k", str(destino)],
                       check=True)
        return
    regiao = os.environ["AZURE_SPEECH_REGION"]
    url = f"https://{regiao}.tts.speech.microsoft.com/cognitiveservices/v1"
    cab = {
        "Ocp-Apim-Subscription-Key": os.environ["AZURE_SPEECH_KEY"],
        "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3",
        "User-Agent": "updates-anestesia",
    }
    corpo = ssml(bloco).encode("utf-8")
    for tentativa in range(5):
        r = requests.post(url, headers=cab, data=corpo, timeout=180)
        if r.status_code == 200:
            destino.write_bytes(r.content)
            return
        log(f"Azure respondeu {r.status_code}: {r.text[:300]}")
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(10 * (tentativa + 1))
            continue
        r.raise_for_status()
    raise RuntimeError("Falha repetida no Azure Speech")


def gerar_mp3(segmentos, saida, pausa_s=2):
    """segmentos = [lista de falas, ...]; junta-os por ordem com uma pausa entre eles."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        silencio = tmp / "pausa.mp3"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        "anullsrc=r=24000:cl=mono", "-t", str(pausa_s), "-b:a", "96k",
                        str(silencio)], check=True)
        partes, i = [], 0
        for s, falas in enumerate(segmentos):
            if s > 0:
                partes.append(silencio)
            for bloco in blocos_ssml(falas):
                p = tmp / f"parte{i:03d}.mp3"
                log(f"A sintetizar segmento {s + 1}, bloco {i + 1} ({len(bloco)} falas)…")
                sintetizar(bloco, p)
                partes.append(p)
                i += 1
        lista = tmp / "lista.txt"
        lista.write_text("".join(f"file '{p}'\n" for p in partes))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", str(lista), "-ar", "24000", "-ac", "1",
                        "-c:a", "libmp3lame", "-b:a", "96k", str(saida)], check=True)


def duracao_segundos(mp3):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(mp3)],
                         capture_output=True, text=True, check=True).stdout
    return int(float(out.strip()))


# ---------------------------------------------------------------- GitHub release
def publicar_release(tag, titulo, mp3):
    repo = os.environ["GITHUB_REPOSITORY"]
    if MODO_TESTE:
        return f"https://github.com/{repo}/releases/download/{tag}/{mp3.name}"
    subprocess.run(["gh", "release", "create", tag, str(mp3), "--title", titulo,
                    "--notes", titulo, "--repo", repo], check=True)
    return f"https://github.com/{repo}/releases/download/{tag}/{mp3.name}"


def release_existe(tag):
    if MODO_TESTE:
        return False
    r = subprocess.run(["gh", "release", "view", tag, "--repo", os.environ["GITHUB_REPOSITORY"]],
                       capture_output=True)
    return r.returncode == 0


# ---------------------------------------------------------------- RSS
def url_base():
    dono, nome = os.environ["GITHUB_REPOSITORY"].split("/")
    return f"https://{dono.lower()}.github.io/{nome}/"


def escrever_feed(cfg, episodios):
    ITS = "http://www.itunes.com/dtds/podcast-1.0.dtd"
    ET.register_namespace("itunes", ITS)
    ET.register_namespace("atom", "http://www.w3.org/2005/Atom")
    rss = ET.Element("rss", {"version": "2.0"})
    ch = ET.SubElement(rss, "channel")
    base = url_base()

    def sub(pai, tag, texto=None, **attrs):
        el = ET.SubElement(pai, tag, attrs)
        if texto is not None:
            el.text = texto
        return el

    sub(ch, "title", cfg["titulo"])
    sub(ch, "link", base)
    sub(ch, "language", "pt-PT")
    sub(ch, "description", cfg["descricao"])
    sub(ch, f"{{{ITS}}}author", cfg["titulo"])
    sub(ch, f"{{{ITS}}}explicit", "false")
    sub(ch, f"{{{ITS}}}type", "episodic")
    sub(ch, f"{{{ITS}}}image", href=base + cfg["capa"])
    img = sub(ch, "image")
    sub(img, "url", base + cfg["capa"])
    sub(img, "title", cfg["titulo"])
    sub(img, "link", base)
    cat = sub(ch, f"{{{ITS}}}category", text=cfg["categoria"][0])
    sub(cat, f"{{{ITS}}}category", text=cfg["categoria"][1])
    # O email só é publicado se for pedido (necessário apenas para diretórios como o Spotify).
    email_dono = os.environ.get("PODCAST_EMAIL", "")
    if email_dono and os.environ.get("PUBLICAR_EMAIL") == "1":
        dono = sub(ch, f"{{{ITS}}}owner")
        sub(dono, f"{{{ITS}}}name", cfg["titulo"])
        sub(dono, f"{{{ITS}}}email", email_dono)
    sub(ch, "{http://www.w3.org/2005/Atom}link", href=base + cfg["feed"],
        rel="self", type="application/rss+xml")

    for ep in episodios[:MAX_EPISODIOS_FEED]:
        it = sub(ch, "item")
        sub(it, "title", ep["titulo"])
        sub(it, "description", ep["descricao"])
        sub(it, "guid", ep["tag"], isPermaLink="false")
        sub(it, "pubDate", ep["pubDate"])
        sub(it, "enclosure", url=ep["url"], length=str(ep["bytes"]), type="audio/mpeg")
        sub(it, f"{{{ITS}}}duration", str(ep["duracao"]))
        sub(it, f"{{{ITS}}}explicit", "false")

    DOCS.mkdir(exist_ok=True)
    ET.indent(rss)
    ET.ElementTree(rss).write(DOCS / cfg["feed"], encoding="utf-8", xml_declaration=True)


# ---------------------------------------------------------------- principal
def ler_episodios(cfg):
    return json.loads(cfg["json"].read_text()) if cfg["json"].exists() else []


def publicar_episodio(cfg, data_str, titulo_doc, falas, descricao, lisboa):
    """Gera o MP3, publica-o e atualiza o JSON e o feed do podcast. Devolve os caracteres usados."""
    tag = cfg["tag"] + data_str
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = pathlib.Path(tmp) / cfg["mp3"].format(data=data_str)
        gerar_mp3([falas], mp3)
        dur = duracao_segundos(mp3)
        tamanho = mp3.stat().st_size
        log(f"[{cfg['titulo']}] Áudio: {dur // 60} min {dur % 60} s, {tamanho / 1e6:.1f} MB")
        url = publicar_release(tag, titulo_doc, mp3)

    episodios = [e for e in ler_episodios(cfg) if e["tag"] != tag]
    episodios.insert(0, {
        "tag": tag,
        "titulo": titulo_doc,
        "descricao": descricao.strip() or titulo_doc,
        "pubDate": email.utils.format_datetime(dt.datetime.now(lisboa)),
        "url": url,
        "bytes": tamanho,
        "duracao": dur,
        "caracteres": caracteres(falas),
    })
    cfg["json"].write_text(json.dumps(episodios, ensure_ascii=False, indent=2))
    escrever_feed(cfg, episodios)
    log(f"[{cfg['titulo']}] Feed atualizado.")
    return caracteres(falas)


def main():
    lisboa = ZoneInfo("Europe/Lisbon")
    data_str = (os.environ.get("DATA_EPISODIO") or "").strip() or dt.datetime.now(lisboa).strftime("%Y-%m-%d")
    log(f"Episódios de {data_str}")
    anest, news = PODCASTS["anestesia"], PODCASTS["noticias"]

    feito_anest = release_existe(anest["tag"] + data_str)
    feito_news = release_existe(news["tag"] + data_str)
    if feito_anest and feito_news:
        log("Os dois episódios de hoje já foram publicados. Nada a fazer.")
        return 0

    # O guião de anestesia é guardado depois do das notícias: quando existe, os dois estão prontos.
    titulo_doc, html_doc = obter_guiao_html(os.environ[anest["pasta_env"]], data_str)
    if not html_doc:
        log("Ainda não há guião de anestesia para esta data. Tento na próxima execução.")
        return 0

    # Limite mensal de caracteres (escalão gratuito do Azure: 500 000/mês), somando os dois podcasts.
    hoje = {anest["tag"] + data_str, news["tag"] + data_str}
    usado = sum(e.get("caracteres", 0)
                for cfg in (anest, news) for e in ler_episodios(cfg)
                if e["tag"] not in hoje and e["tag"].split("-", 1)[1][:7] == data_str[:7])
    disponivel = LIMITE_MENSAL - usado
    log(f"Caracteres já usados este mês: {usado}; disponíveis: {disponivel}.")

    # 1) Anestesia (prioritária)
    if feito_anest:
        log("O episódio de anestesia de hoje já existe.")
    else:
        falas, area, pontos = extrair(html_doc)
        if len(falas) < anest["min_falas"]:
            log(f"Só encontrei {len(falas)} falas no guião de anestesia — formato inesperado.")
            return 1
        log(f"«{titulo_doc}»: {len(falas)} falas, {caracteres(falas)} caracteres.")
        if caracteres(falas) > disponivel:
            log("Não há caracteres suficientes este mês para o tema de anestesia. Sem áudio hoje.")
            return 0
        descricao = (area + "\n\n" if area else "") + " ".join(pontos)
        disponivel -= publicar_episodio(anest, data_str, titulo_doc, falas, descricao, lisboa)

    # 2) Notícias (com o que sobrar do limite)
    if feito_news:
        log("O episódio de notícias de hoje já existe.")
        return 0
    titulo_news, html_news = obter_guiao_html(os.environ.get(news["pasta_env"], ""), data_str, "-noticias") \
        if os.environ.get(news["pasta_env"]) else (None, None)
    if not html_news:
        log("Não encontrei o guião de notícias de hoje; hoje não há episódio de notícias.")
        return 0
    falas_news, area_news, _ = extrair(html_news)
    log(f"«{titulo_news}»: {len(falas_news)} falas, {caracteres(falas_news)} caracteres.")
    if len(falas_news) < news["min_falas"]:
        log("Guião de notícias com formato inesperado; hoje não há episódio de notícias.")
        return 0
    falas_news = cortar_noticias(falas_news, disponivel)
    if not falas_news:
        return 0
    publicar_episodio(news, data_str, titulo_news, falas_news,
                      area_news or "Notícias do dia: atualidade, desporto e ténis.", lisboa)
    return 0


if __name__ == "__main__":
    sys.exit(main())
