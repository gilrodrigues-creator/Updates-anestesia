"""MODELO de resumo em diapositivos (PDF 16:9, 10 páginas) de um episódio de anestesia.
Exemplo real: episódio de 2026-12-09 (decúbito lateral no recobro pediátrico).
A tarefa diária usa-o como referência de estilo: copia a estrutura, as cores, as funções
slide/caixa/seta/bullets e o tipo de gráficos, e troca o conteúdo pelo do tema do dia.
Gera resumo.pdf com matplotlib (fonte Fira Sans, com recurso a DejaVu Sans)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Ellipse, Rectangle

plt.rcParams["font.family"] = ["Fira Sans", "DejaVu Sans"]
plt.rcParams["pdf.fonttype"] = 42

NAVY = "#14213D"; TEAL = "#1F8A8A"; CORAL = "#E4572E"; GREY = "#6B7280"
LIGHT = "#F3F5F8"; INK = "#1F2937"; TEAL_L = "#D4EEEE"; CORAL_L = "#FBE0D8"
W, H = 13.333, 7.5
TITULO = "Decúbito lateral no recobro pediátrico"
RODAPE = "Updates em Anestesia · 9 dez 2026 · Feng B et al., JAMA Pediatrics 2026"
total = 10
pagina = [0]


def slide(titulo, sub=None):
    pagina[0] += 1
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.add_patch(Rectangle((0, H - 0.08), W, 0.08, color=TEAL))
    ax.text(0.6, H - 0.75, titulo, fontsize=26, weight="bold", color=NAVY, va="center")
    if sub:
        ax.text(0.6, H - 1.25, sub, fontsize=13.5, color=GREY, va="center")
    ax.text(0.6, 0.3, RODAPE, fontsize=9, color=GREY)
    ax.text(W - 0.6, 0.3, f"{pagina[0]}/{total}", fontsize=9, color=GREY, ha="right")
    return fig, ax


def caixa(ax, x, y, w, h, fc=LIGHT, ec=None, r=0.12):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec or fc, lw=1.4))


def seta(ax, a, b, cor=GREY, lw=2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=18, color=cor, lw=lw))


def bullets(ax, x, y, linhas, size=14, gap=0.52, cor=INK, marca=TEAL):
    for i, l in enumerate(linhas):
        cont = l.startswith("   ")
        if not cont:
            ax.text(x, y - i * gap, "●", fontsize=size * 0.6, color=marca, va="center")
        ax.text(x + 0.3, y - i * gap, l.strip(), fontsize=size, color=cor, va="center")


pdf = PdfPages("resumo.pdf")

# 1 — Capa
pagina[0] += 1
fig = plt.figure(figsize=(W, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
ax.set_xlim(0, W); ax.set_ylim(0, H)
ax.add_patch(Rectangle((0, 0), W, H, color=NAVY))
ax.add_patch(Rectangle((0.8, 4.55), 0.12, 1.6, color=TEAL))
ax.text(1.2, 5.75, "UPDATES EM ANESTESIA · RESUMO DO EPISÓDIO", fontsize=13, color="#9FB3C8", weight="bold")
ax.text(1.2, 5.0, TITULO, fontsize=38, color="white", weight="bold")
ax.text(1.2, 4.3, "Ensaio aleatorizado multicêntrico · JAMA Pediatrics, dezembro 2026", fontsize=17, color="#D9E2EC")
for i, (n, l) in enumerate([("1264", "crianças, 1–12 anos"), ("14", "hospitais"),
                            ("13,2% → 4,1%", "hipoxemia no recobro"), ("NNT 11", "para evitar um episódio")]):
    x = 1.2 + i * 2.9
    ax.text(x, 2.6, n, fontsize=24, color="white", weight="bold")
    ax.text(x, 2.1, l, fontsize=12, color="#9FB3C8")
ax.text(1.2, 0.7, "Pediatria · estudo novo  |  Episódio de 9 de dezembro de 2026", fontsize=11, color="#9FB3C8")
pdf.savefig(fig); plt.close(fig)

# 2 — Mensagem central
fig, ax = slide("A pergunta e a resposta",
                "Deitar a criança de lado no recobro reduz a hipoxemia? Sim — e muito.")
caixa(ax, 0.6, 1.2, 5.6, 4.6, fc=LIGHT)
ax.text(0.95, 5.25, "Porque importa", fontsize=17, weight="bold", color=NAVY)
bullets(ax, 0.95, 4.55, ["A posição lateral é ensinada há décadas…",
                         "…mas muitos recobros mantêm as crianças",
                         "   de costas, por comodidade.",
                         "Havia pouca evidência aleatorizada",
                         "   em pediatria.",
                         "Intervenção sem custo e sem fármacos."], size=13.5)
caixa(ax, 6.7, 1.2, 6.0, 4.6, fc=TEAL_L)
ax.text(7.05, 5.25, "Resultado principal", fontsize=17, weight="bold", color=NAVY)
ax.text(7.05, 4.2, "13,2%", fontsize=44, weight="bold", color=CORAL)
ax.text(7.05, 3.6, "decúbito dorsal", fontsize=13, color=GREY)
seta(ax, (9.35, 4.4), (10.15, 4.4), cor=NAVY, lw=2.5)
ax.text(10.35, 4.2, "4,1%", fontsize=44, weight="bold", color=TEAL)
ax.text(10.35, 3.6, "decúbito lateral", fontsize=13, color=GREY)
ax.text(7.05, 2.6, "Risco relativo ajustado 0,31  (IC 95% 0,20–0,47)", fontsize=14, color=INK)
ax.text(7.05, 2.0, "Número necessário tratar: 11", fontsize=14, color=INK, weight="bold")
ax.text(7.05, 1.5, "Hipoxemia = SpO₂ ≤ 90% durante ≥ 5 s", fontsize=11.5, color=GREY)
pdf.savefig(fig); plt.close(fig)

# 3 — Desenho do estudo
fig, ax = slide("Desenho do estudo", "Ensaio aleatorizado, aberto, 14 hospitais em 7 províncias da China · março–agosto 2026")
pico = [("P", "População", "1–12 anos, ASA I–II\ncirurgia programada de ambulatório\nanestesia geral"),
        ("I", "Intervenção", "Decúbito lateral desde a chegada\nao recobro (ainda intubada)\naté à alta"),
        ("C", "Comparador", "Decúbito dorsal\nnas mesmas condições"),
        ("O", "Desfecho primário", "Hipoxemia (SpO₂ ≤ 90%, ≥ 5 s)\ndo posicionamento\naté à alta do recobro")]
for i, (l, t, d) in enumerate(pico):
    x = 0.6 + i * 3.1
    caixa(ax, x, 3.35, 2.9, 2.55, fc=LIGHT)
    ax.add_patch(Ellipse((x + 0.5, 5.4), 0.62, 0.62, color=TEAL))
    ax.text(x + 0.5, 5.4, l, fontsize=17, color="white", weight="bold", ha="center", va="center")
    ax.text(x + 0.95, 5.4, t, fontsize=14, weight="bold", color=NAVY, va="center")
    ax.text(x + 0.25, 4.65, d, fontsize=11.5, color=INK, va="top", linespacing=1.5)
# fluxo
caixa(ax, 0.6, 1.0, 2.6, 1.6, fc=NAVY)
ax.text(1.9, 2.0, "1264", fontsize=24, color="white", weight="bold", ha="center")
ax.text(1.9, 1.4, "aleatorizadas\nidade média 4,8 a · ~70% rapazes", fontsize=9.5, color="#D9E2EC", ha="center", linespacing=1.3)
seta(ax, (3.3, 2.15), (4.4, 2.35)); seta(ax, (3.3, 1.45), (4.4, 1.25))
caixa(ax, 4.5, 2.0, 2.4, 0.75, fc=TEAL_L); ax.text(5.7, 2.37, "Lateral · n = 634", fontsize=12.5, ha="center", va="center", weight="bold", color=NAVY)
caixa(ax, 4.5, 0.85, 2.4, 0.75, fc=CORAL_L); ax.text(5.7, 1.22, "Dorsal · n = 630", fontsize=12.5, ha="center", va="center", weight="bold", color=NAVY)
# linha temporal
ax.text(7.6, 2.75, "Percurso no recobro", fontsize=13, weight="bold", color=NAVY)
etapas = ["Chegada\nintubada", "Aleatorização\ne posição", "Extubação\nno recobro", "Alta do\nrecobro"]
for i, e in enumerate(etapas):
    x = 7.9 + i * 1.5
    ax.add_patch(Ellipse((x, 1.85), 0.28, 0.28, color=TEAL if i else GREY))
    ax.text(x, 1.35, e, fontsize=10, ha="center", va="top", color=INK, linespacing=1.3)
    if i < 3:
        ax.plot([x + 0.16, x + 1.34], [1.85, 1.85], color=GREY, lw=1.5)
ax.annotate("", xy=(12.4, 2.25), xytext=(9.4, 2.25), arrowprops=dict(arrowstyle="<->", color=TEAL, lw=1.5))
ax.text(10.9, 2.38, "janela de medição", fontsize=9.5, color=TEAL, ha="center")
pdf.savefig(fig); plt.close(fig)

# 4 — Resultado primário (gráfico)
fig, ax = slide("Desfecho primário: hipoxemia", "Incidência de SpO₂ ≤ 90% (≥ 5 s) entre o posicionamento e a alta do recobro")
g = fig.add_axes([0.07, 0.17, 0.42, 0.62])
barras = g.bar(["Decúbito dorsal", "Decúbito lateral"], [13.2, 4.1], color=[CORAL, TEAL], width=0.55)
for b, v in zip(barras, [13.2, 4.1]):
    g.text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v:.1f}%".replace(".", ","), ha="center", fontsize=18, weight="bold", color=NAVY)
g.set_ylim(0, 16); g.set_ylabel("Crianças com hipoxemia (%)", fontsize=12, color=GREY)
for s in ("top", "right"): g.spines[s].set_visible(False)
g.tick_params(labelsize=12.5); g.grid(axis="y", alpha=0.25)
caixa(ax, 7.2, 1.3, 5.5, 4.6, fc=LIGHT)
ax.text(7.55, 5.35, "Como ler", fontsize=17, weight="bold", color=NAVY)
bullets(ax, 7.55, 4.65, ["Redução absoluta ≈ 9 pontos percentuais",
                         "Risco relativo ajustado 0,31",
                         "   IC 95% 0,20–0,47",
                         "NNT ≈ 11 crianças",
                         "Efeito > 2/3 de redução relativa"], size=13.5)
ax.text(7.55, 1.75, "Saturação medida por oxímetro: desfecho\nobjetivo, pouco sensível à ausência de ocultação.", fontsize=11, color=GREY, linespacing=1.4)
pdf.savefig(fig); plt.close(fig)

# 5 — Secundários
fig, ax = slide("Desfechos secundários", "Benefício consistente em todos os desfechos respiratórios, sem custo em tempo")
g = fig.add_axes([0.06, 0.17, 0.55, 0.62])
cats = ["Hipoxemia grave\n(SpO₂ ≤ 85%)", "Resgate da\nvia aérea", "Tosse"]
dors = [8.9, 11.9, 7.8]; lat = [1.9, 3.0, 3.3]; rr = ["aRR 0,21", "aRR 0,25", ""]
import numpy as np
x = np.arange(3); wd = 0.36
b1 = g.bar(x - wd / 2, dors, wd, color=CORAL, label="Dorsal")
b2 = g.bar(x + wd / 2, lat, wd, color=TEAL, label="Lateral")
for bs, vs in ((b1, dors), (b2, lat)):
    for b, v in zip(bs, vs):
        g.text(b.get_x() + b.get_width() / 2, v + 0.25, f"{v:.1f}%".replace(".", ","), ha="center", fontsize=12, weight="bold", color=NAVY)
for i, r in enumerate(rr):
    if r: g.text(i, 13.6, r, ha="center", fontsize=11.5, color=GREY)
g.set_xticks(x, cats, fontsize=12); g.set_ylim(0, 14.5); g.set_ylabel("%", color=GREY)
for s in ("top", "right"): g.spines[s].set_visible(False)
g.legend(frameon=False, fontsize=12, loc="upper right", bbox_to_anchor=(1.0, 0.93)); g.grid(axis="y", alpha=0.25)
caixa(ax, 8.6, 1.3, 4.1, 4.6, fc=LIGHT)
ax.text(8.9, 5.35, "Tempos (minutos)", fontsize=16, weight="bold", color=NAVY)
ax.text(10.75, 4.7, "Lateral", fontsize=11.5, color=TEAL, weight="bold", ha="center")
ax.text(11.85, 4.7, "Dorsal", fontsize=11.5, color=CORAL, weight="bold", ha="center")
for i, (n, a, b, nota) in enumerate([("Até à extubação", "31,4", "32,0", "sem diferença"),
                                     ("No recobro", "57,1", "59,6", "−2,5 min (clin. irrelevante)")]):
    y = 4.05 - i * 1.35
    ax.text(8.9, y, n, fontsize=12.5, color=INK, va="center")
    ax.text(10.75, y, a, fontsize=15, weight="bold", color=NAVY, ha="center", va="center")
    ax.text(11.85, y, b, fontsize=15, weight="bold", color=NAVY, ha="center", va="center")
    ax.text(8.9, y - 0.45, nota, fontsize=10, color=GREY, va="center")
ax.text(8.9, 1.65, "A posição lateral não atrasou\na extubação nem a alta.", fontsize=11.5, color=INK, linespacing=1.4)
pdf.savefig(fig); plt.close(fig)

# 6 — Consistência com adultos (forest)
fig, ax = slide("Consistência: crianças e adultos", "Dois ensaios multicêntricos grandes, efeito de magnitude semelhante")
g = fig.add_axes([0.26, 0.2, 0.36, 0.55])
estudos = [("Crianças · JAMA Pediatrics 2026\n1264 crianças · recobro", 0.31, 0.20, 0.47),
           ("Adultos sedados · BMJ 2025\n2143 adultos · 1.os 10 min", 0.36, 0.27, 0.49)]
for i, (n, rr_, lo, hi) in enumerate(estudos):
    y = 1 - i
    g.plot([lo, hi], [y, y], color=NAVY, lw=2.5)
    g.plot(rr_, y, "s", color=TEAL, ms=14)
    g.text(hi + 0.04, y, f"{rr_:.2f} ({lo:.2f}–{hi:.2f})".replace(".", ","), va="center", fontsize=12, color=INK)
g.axvline(1, color=GREY, ls="--", lw=1)
g.set_yticks([1, 0], [e[0] for e in estudos], fontsize=11.5)
g.set_xlim(0.1, 1.15); g.set_ylim(-0.6, 1.6)
g.set_xlabel("Risco relativo ajustado de hipoxemia (lateral vs dorsal)", fontsize=11.5, color=GREY)
g.text(0.12, 1.45, "← favorece lateral", fontsize=10.5, color=TEAL)
for s in ("top", "right", "left"): g.spines[s].set_visible(False)
g.tick_params(axis="y", length=0)
caixa(ax, 8.6, 1.3, 4.1, 4.6, fc=LIGHT)
ax.text(8.9, 5.35, "Adultos (BMJ 2025)", fontsize=15, weight="bold", color=NAVY)
bullets(ax, 8.9, 4.65, ["Hipoxemia 15,0% → 5,4%",
                        "Grave 4,8% → 0,7%",
                        "Resgate 13,8% → 6,3%"], size=12.5)
ax.text(8.9, 2.75, "Outros dados", fontsize=15, weight="bold", color=NAVY)
ax.text(8.9, 2.4, "Ensaio indiano 2025 (110 crianças):\nextubação lateral com melhor\nqualidade, menos tosse.", fontsize=11, color=INK, va="top", linespacing=1.4)
pdf.savefig(fig); plt.close(fig)

# 7 — Mecanismo (esquema)
fig, ax = slide("Porque funciona (hipótese fisiológica)", "Gravidade e via aérea superior — mecanismo plausível, não testado no ensaio")
for k, (x0, nome, cor, fc) in enumerate([(0.9, "Decúbito dorsal", CORAL, CORAL_L), (6.9, "Decúbito lateral", TEAL, TEAL_L)]):
    caixa(ax, x0 - 0.3, 1.2, 5.6, 4.7, fc=fc)
    ax.text(x0, 5.4, nome, fontsize=17, weight="bold", color=cor)
    # via aérea estilizada: tubo
    ax.add_patch(Rectangle((x0 + 0.6, 2.4), 3.6, 0.9, fc="white", ec=NAVY, lw=2))
    ax.text(x0 + 2.4, 2.12, "faringe", fontsize=10.5, color=GREY, ha="center")
    if k == 0:
        ax.add_patch(Ellipse((x0 + 2.4, 3.15), 1.6, 0.9, fc=cor, alpha=0.85))
        ax.text(x0 + 2.4, 3.7, "língua / tecidos moles", fontsize=10.5, ha="center", color=INK)
        seta(ax, (x0 + 4.7, 4.4), (x0 + 4.7, 3.4), cor=NAVY); ax.text(x0 + 4.85, 3.9, "g", fontsize=14, style="italic", color=NAVY)
        ax.text(x0, 1.45, "Língua e tecidos caem para trás → obstrução;\nsecreções escorrem para a laringe.", fontsize=11, color=INK, linespacing=1.4)
    else:
        ax.add_patch(Ellipse((x0 + 2.4, 3.9), 1.6, 0.7, fc=cor, alpha=0.85))
        ax.text(x0 + 2.4, 4.45, "tecidos deslocados", fontsize=10.5, ha="center", color=INK)
        seta(ax, (x0 + 4.7, 4.4), (x0 + 4.7, 3.4), cor=NAVY); ax.text(x0 + 4.85, 3.9, "g", fontsize=14, style="italic", color=NAVY)
        ax.annotate("", xy=(x0 + 4.0, 2.85), xytext=(x0 + 0.8, 2.85), arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=2.5))
        ax.text(x0 + 2.4, 2.6, "fluxo livre", fontsize=10.5, ha="center", color=TEAL, weight="bold")
        ax.text(x0, 1.45, "A gravidade afasta os tecidos da faringe;\nsecreções drenam pela boca.", fontsize=11, color=INK, linespacing=1.4)
ax.text(0.6, 0.75, "Na criança: língua proporcionalmente grande, amígdalas e adenoides — efeito potencialmente maior.", fontsize=11.5, color=GREY)
pdf.savefig(fig); plt.close(fig)

# 8 — Qualidade e limitações
fig, ax = slide("Qualidade da evidência e limitações", "Pontos fortes e fragilidades a ter em conta antes de generalizar")
caixa(ax, 0.6, 1.0, 5.9, 4.9, fc=TEAL_L)
ax.text(0.95, 5.35, "Pontos fortes", fontsize=17, weight="bold", color=TEAL)
bullets(ax, 0.95, 4.65, ["Aleatorizado, 1264 crianças, 14 centros",
                         "Desfecho primário objetivo (oxímetro)",
                         "Efeito grande e consistente",
                         "Coerente com o ensaio em adultos",
                         "Intervenção simples, sem custo"], size=13)
caixa(ax, 6.8, 1.0, 5.9, 4.9, fc=CORAL_L)
ax.text(7.15, 5.35, "Limitações", fontsize=17, weight="bold", color=CORAL)
bullets(ax, 7.15, 4.65, ["Ensaio aberto (resgate pode ter viés)",
                         "Só ASA I–II, 1–12 anos, ambulatório",
                         "Sem lactentes < 1 ano, SAOS, obesidade",
                         "Extubação no recobro (≠ prática local)",
                         "Desfecho intermédio (SpO₂)",
                         "Só centros chineses",
                         "Lado e vigilância: não descritos no resumo"], size=12.5, marca=CORAL)
pdf.savefig(fig); plt.close(fig)

# 9 — Aplicação prática (algoritmo)
fig, ax = slide("Aplicação prática no recobro", "Proposta de abordagem — adaptar ao contexto e à cirurgia")
nos = [(0.7, 3.9, "Criança chega ao recobro\n(via aérea ainda a acordar)", NAVY, "white"),
       (4.1, 3.9, "Há contraindicação à\nposição lateral? (penso,\ndrenos, ferida)", LIGHT, INK),
       (7.7, 4.85, "Não → decúbito lateral\ncomo padrão", TEAL, "white"),
       (7.7, 2.8, "Sim → adaptar o lado\nou decidir caso a caso", CORAL_L, INK)]
for x0, y0, t, fc, tc in nos:
    caixa(ax, x0, y0, 3.0, 1.35, fc=fc)
    ax.text(x0 + 1.5, y0 + 0.67, t, fontsize=11.5, ha="center", va="center", color=tc, linespacing=1.35, weight="bold" if fc in (NAVY, TEAL) else None)
seta(ax, (3.75, 4.57), (4.05, 4.57)); seta(ax, (7.15, 4.85), (7.65, 5.4)); seta(ax, (7.15, 4.3), (7.65, 3.5))
caixa(ax, 11.0, 2.8, 1.75, 3.4, fc=LIGHT)
ax.text(11.88, 5.85, "Sempre", fontsize=13, weight="bold", color=NAVY, ha="center")
ax.text(11.1, 5.45, "• face e tórax\n   virados para\n   quem vigia\n• oxímetro bem\n   colocado\n• acesso venoso\n   protegido\n• grades da cama", fontsize=10, color=INK, va="top", linespacing=1.3)
caixa(ax, 0.7, 1.0, 10.0, 1.45, fc=LIGHT)
ax.text(1.0, 2.05, "Se houver obstrução: a posição não substitui as manobras", fontsize=13, weight="bold", color=NAVY)
ax.text(1.0, 1.45, "Elevação do mento · subluxação da mandíbula · oxigénio · pressão positiva se necessário", fontsize=12, color=INK)
pdf.savefig(fig); plt.close(fig)

# 10 — Mensagens-chave e referências
fig, ax = slide("Mensagens-chave")
msgs = [("1", "Em 1264 crianças saudáveis em ambulatório, o decúbito lateral no recobro reduziu a hipoxemia\nde 13,2% para 4,1% (aRR 0,31; NNT 11)."),
        ("2", "Também reduziu hipoxemia grave, resgate da via aérea e tosse, sem atrasar a extubação —\nresultados semelhantes ao ensaio em adultos (BMJ 2025)."),
        ("3", "Intervenção sem custo, mas não dispensa vigilância. Evidência forte para ASA I–II, 1–12 anos;\nincerta em lactentes e crianças de alto risco.")]
for i, (n, t) in enumerate(msgs):
    y = 5.75 - i * 1.15
    ax.add_patch(Ellipse((0.95, y), 0.55, 0.55, color=TEAL))
    ax.text(0.95, y, n, fontsize=15, color="white", weight="bold", ha="center", va="center")
    ax.text(1.45, y, t, fontsize=12.5, color=INK, va="center", linespacing=1.35)
ax.plot([0.6, W - 0.6], [2.55, 2.55], color=LIGHT, lw=2)
ax.text(0.6, 2.25, "Referências", fontsize=12.5, weight="bold", color=NAVY)
refs = ["Feng B, Kong L, Yang L, et al. Lateral vs supine positioning during anesthesia recovery and hypoxemia in children: a randomized clinical trial. JAMA Pediatr. 2026. doi:10.1001/jamapediatrics.2026.5869",
        "Ye H, Chu LH, Xie GH, et al. Effect of lateral versus supine positioning on hypoxaemia in sedated adults: multicentre RCT. BMJ. 2025;390:e084539",
        "Ganigara A, et al. Tracheal extubation quality in lateral and supine positions after GA in children: RCT. J Anaesthesiol Clin Pharmacol. 2025;41:176–182",
        "Priya A, et al. Lateral versus supine extubation in pediatric palatoplasty: RCT. Pediatr Anesth. 2026. doi:10.1002/pan.70362",
        "Wang X, et al. Semirecumbent positioning during anesthesia recovery and postoperative hypoxemia: RCT. JAMA Netw Open. 2024;7(6):e2416797"]
for i, r in enumerate(refs):
    ax.text(0.6, 1.85 - i * 0.28, r, fontsize=8.6, color=GREY)
pdf.savefig(fig); plt.close(fig)

pdf.close()
print("ok", pagina[0])
