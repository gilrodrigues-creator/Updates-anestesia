# Updates em Anestesia — áudio e feed automáticos

Todos os dias, depois de os guiões aparecerem no Google Drive, este repositório faz o seguinte. De segunda a sexta as vozes são do Azure Speech; ao sábado e ao domingo, do Google Cloud Text-to-Speech (vozes WaveNet), para não gastar o limite gratuito do Azure.

Organização das pastas no Drive (o script procura primeiro na subpasta do ano e, por compatibilidade, na pasta de cima):
- **Updates em Anestesia / Episódios diários / AAAA**: guiões de anestesia ("AAAA-MM-DD — Tema");
- **Updates em Anestesia / Resumos / AAAA**: resumos em PDF ("<título do guião> — Resumo.pdf"), dos episódios diários e On demand;
- **Updates em Anestesia / On demand**: guiões On demand (títulos sem data);
- **News by Claude / AAAA**: guiões de notícias ("AAAA-MM-DD — Notícias").

Além disso, os guiões guardados na subpasta **On demand** (dentro de Updates em Anestesia, títulos sem data) são convertidos em episódios com vozes Google e publicados no feed de anestesia, com o título "On demand — …". Se existir em Resumos/AAAA um PDF "<título do guião> — Resumo", o link aparece nas notas do episódio.

1. lê os dois guiões do dia: as notícias (pasta **News by Claude**, "AAAA-MM-DD — Notícias") e o tema de anestesia (pasta **Updates em Anestesia**, "AAAA-MM-DD — Tema");
2. junta-os num só episódio de 20 a 25 minutos, com as notícias primeiro, e converte o diálogo em áudio com o Azure Speech: a Ana com a voz **Raquel** e o Rui com a voz **Duarte**, ambas de português europeu;
3. publica o MP3 e atualiza o feed RSS `https://<utilizador>.github.io/<repositório>/feed.xml`;
4. o Spotify, ou outra app de podcasts, lê esse feed e mostra o episódio.

Tudo corre no GitHub Actions, sem servidor próprio. O script procura os guiões de 15 em 15 minutos, entre as 05:00 e as 07:45 UTC. Começa quando encontra o guião de anestesia do dia, que é sempre guardado depois do das notícias. Se não houver guião de notícias nesse dia, o episódio sai só com a anestesia. Se ainda não houver guião de anestesia, ou se o episódio já tiver sido feito, não faz nada.

---

## Configuração (uma vez, cerca de 30–45 minutos)

### 1. GitHub
1. Crie uma conta em github.com, se ainda não tiver.
2. Crie um repositório **público** chamado `updates-anestesia`. Tem de ser público para o GitHub Pages gratuito e para os ficheiros áudio serem acessíveis.
3. Carregue todos os ficheiros desta pasta com **Add file → Upload files**. Mantenha a estrutura, incluindo a pasta `.github/workflows`.
   - Se o carregamento pelo browser ignorar a pasta `.github`, crie o ficheiro à mão: **Add file → Create new file**, escreva o nome `.github/workflows/episodio.yml` e cole o conteúdo.
4. Vá a **Settings → Actions → General → Workflow permissions** e escolha **Read and write permissions**.
5. Vá a **Settings → Pages**. Em *Source* escolha **Deploy from a branch**, depois o branch **main** e a pasta **/docs**.

### 2. Azure Speech (as vozes)
1. Entre em portal.azure.com (a conta é gratuita, mas pede um cartão para verificação).
2. Crie um recurso **Speech** (pode procurar "Speech service"). Use a região **West Europe** e o escalão de preço **Free F0**.
3. Abra o recurso e vá a **Keys and Endpoint**. Copie a **KEY 1** e a **Location/Region** (por exemplo `westeurope`).

> Custo: o escalão gratuito inclui 500 000 caracteres por mês de vozes neurais. O sistema está feito para caber nesse limite:
> - só há áudio de segunda a sexta;
> - a tarefa diária que escreve os guiões regista os caracteres de cada dia na folha **_Contador do podcast** (pasta Updates em Anestesia). Os episódios têm cerca de 20 minutos e, na última semana do mês, se sobrar margem, crescem até cerca de 25 minutos;
> - este script mantém a sua própria contagem e nunca passa dos 490 000 caracteres por mês. Se faltar margem, corta primeiro nas notícias e nunca no tema de anestesia.

### 3. Google (para o script ler a pasta do Drive)
1. Entre em console.cloud.google.com e crie um projeto (por exemplo `updates-anestesia`).
2. Vá a **APIs e serviços → Biblioteca**, procure **Google Drive API** e clique em **Ativar**.
3. Vá a **IAM e administração → Contas de serviço → Criar conta de serviço**. Dê-lhe um nome e conclua; não precisa de funções.
4. Abra a conta de serviço e vá a **Chaves → Adicionar chave → JSON**. É descarregado um ficheiro `.json`.
5. Copie o email da conta de serviço (termina em `iam.gserviceaccount.com`).
6. No Google Drive, partilhe **as duas pastas**, **Updates em Anestesia** e **News by Claude**, com esse email, com permissão de **Leitor**.

### 4. Segredos no GitHub
No repositório, vá a **Settings → Secrets and variables → Actions**.

No separador **Secrets**, clique em *New repository secret* para cada um:
| Nome | Valor |
|---|---|
| `AZURE_SPEECH_KEY` | a KEY 1 do Azure |
| `AZURE_SPEECH_REGION` | ex.: `westeurope` |
| `GOOGLE_SA_JSON` | o conteúdo completo do ficheiro `.json` (abra-o num editor de texto e copie tudo) |

No separador **Variables**:
| Nome | Valor |
|---|---|
| `PODCAST_EMAIL` | o seu email; o Spotify envia para aqui o código de verificação |

### 5. Primeiro teste
1. Vá a **Actions → Episódio diário → Run workflow**.
2. No campo da data, escreva `2026-12-07` e clique em **Run workflow**.
   (Para esse dia só existe o guião de anestesia; o teste completo, com notícias, pode ser feito a partir do primeiro dia com os dois guiões.)
3. Ao fim de 2–4 minutos deve aparecer um "release" com o MP3, e o ficheiro `docs/feed.xml` fica preenchido.
4. Abra `https://<utilizador>.github.io/updates-anestesia/feed.xml` no browser para confirmar.

### 6. Ouvir no telemóvel e no Tesla (sem publicar o podcast)
1. Instale o **Pocket Casts** (gratuito, iPhone e Android).
2. No separador de pesquisa, cole o endereço `https://<utilizador>.github.io/updates-anestesia/feed.xml` e subscreva o podcast.
3. Nas definições do podcast, ative a **transferência automática** de episódios novos, para que o episódio já esteja no telemóvel de manhã.
4. No Tesla, emparelhe o telemóvel por Bluetooth, se ainda não estiver emparelhado. O som sai pelo carro e os comandos do volante funcionam.

O podcast não fica listado no Spotify, na Apple nem em nenhum diretório; só o encontra quem tiver o endereço do feed.

---

### 7. Google Cloud Text-to-Speech (fins de semana e On demand)
1. Em console.cloud.google.com, escolha o **mesmo projeto** da conta de serviço.
2. **APIs e serviços → Biblioteca**: procure **Cloud Text-to-Speech API** e clique em **Ativar**.
3. **Faturação**: associe uma conta de faturação ao projeto (é obrigatório, mesmo dentro do escalão gratuito de 4 milhões de caracteres WaveNet por mês).
4. **Faturação → Orçamentos e alertas**: crie um orçamento de 1 € para este projeto, com alertas a 50%, 90% e 100%.
5. No Drive, a subpasta **On demand** herda a partilha da pasta Updates em Anestesia; não é preciso partilhá-la de novo.
6. O script nunca passa dos 3 500 000 caracteres Google por mês (variável `LIMITE_MENSAL_GOOGLE`).

## Manutenção
- **Mudar as vozes**: crie as variáveis `VOZ_ANA` e `VOZ_RUI` com outro nome de voz do Azure (por exemplo `pt-PT-FernandaNeural`), e `VOZ_ANA_GOOGLE` e `VOZ_RUI_GOOGLE` com outra voz Google (por exemplo `pt-PT-Wavenet-B`). Sem estas variáveis, o script escolhe a primeira voz WaveNet pt-PT feminina e masculina.
- **Refazer um episódio**: apague o release desse dia (em *Releases*) e corra o workflow manualmente com essa data.
- O feed guarda os últimos 60 episódios.
