<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — grupos de foco sintéticos para criativos publicitários" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>Grupos de foco sintéticos para criativos publicitários — um sinal de triagem
  rápido e honesto antes de você contratar pesquisa com pessoas.</strong>
</p>

<p align="center">
  Teste anúncios, banners e criativos com um painel de cobertura de personas de IA, receba
  pontuações vinculadas a evidências em rubricas estáveis e leia um relatório pronto para
  a decisão. Auto-hospedado, com suas próprias chaves do provedor.
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-blue" alt="Licença: GPLv3 ou comercial"></a>
  <img src="https://img.shields.io/badge/python-3.11-blue" alt="Python 3.11">
  <img src="https://img.shields.io/badge/tests-229%20offline-brightgreen" alt="229 testes offline">
  <img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="Feito com FastAPI">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es-ES.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="#see-it-in-action"><strong>Ver em ação</strong></a> ·
  <a href="#quickstart"><strong>Início rápido</strong></a> ·
  <a href="#license"><strong>Licença</strong></a>
</p>

> **Rótulo honesto.** O AdTestPro produz avaliações de anúncios válidas segundo o esquema e
> vinculadas a evidências. É um sinal experimental de triagem de criativos — não um substituto
> da pesquisa com pessoas — e não faz alegações de CTR, vendas ou incremento causal.

[Ver em ação](#see-it-in-action) · [Problema](#problem) · [O que você recebe](#what-you-get) · [Como funciona](#how-it-works) · [Início rápido](#quickstart) · [Configuração](#configuration) · [API](#api) · [Auto-hospedagem e segurança](#self-hosting) · [Benchmarks e rigor](#benchmarks-rigor) · [Pesquisa](#research-grounding) · [Roteiro](#roadmap) · [Equipe OpenCode](#team) · [Licença](#license)

<a id="see-it-in-action"></a>
## Ver em ação

Quer ver a saída completa antes de executar qualquer coisa? Abra um relatório real:
**[Instantly — captação automatizada (PDF, painel de 25 personas)](examples/instantly-automated-outreach.pdf)** ou
**[Estimativas de reforma com IA (PDF, painel de 25 personas)](examples/ai-remodelling-estimates.pdf)** —
contexto da execução, gráficos de resumo visual, pontuações por dimensão, temas da audiência,
extração estruturada, painel de cobertura e metodologia.

| Brief guiado | Definição de audiência |
|---|---|
| **Etapa 1** — envie o criativo com uma prévia local instantânea; ele é analisado uma vez e nunca é armazenado entre execuções. | **Etapa 2** — as personas são construídas apenas a partir do que você fornece: idades, localização, interesses, pontos de dor, familiaridade, além de segmentação opcional. |
| ![Brief de avaliação guiado com prévia local da imagem](assets/screenshot-brief.png) | ![Formulário de definição de audiência](assets/screenshot-audience.png) |

| Preparação da pesquisa | Estado pendente honesto |
|---|---|
| **Etapa 3** — escolha até 5 perguntas de um banco de dez e dimensione o painel (1–25 personas); o resumo da execução acompanha a sua seleção. | Sem barras de progresso falsas: uma linha de status e um cronômetro enquanto as personas respondem de forma independente. |
| ![Preparação da pesquisa com cartões de perguntas e tamanho do painel](assets/screenshot-research-setup.png) | ![Estado pendente honesto enquanto a avaliação é executada](assets/screenshot-pending.png) |

<a id="problem"></a>
## O problema que o AdTestPro resolve

A pesquisa com pessoas é o padrão ouro, mas leva semanas e custa milhares.
A revisão por intuição é instantânea, mas não calibrada. O AdTestPro fica no meio:
**ciclos de feedback na velocidade de um flash poll** que permitem testar um conceito
criativo, obter pontuações estruturadas de 1–25 personas de IA, iterar e repetir — antes
de se comprometer com uma validação humana cara. Execute o mesmo brief com
criativos diferentes para comparar sinais, ou mude uma variável por vez
para isolar o que faz a diferença.

Use-o para triar várias direções rapidamente e levar os candidatos mais fortes
a um painel humano — não para substituir esse painel.

<a id="what-you-get"></a>
## O que você recebe

| Recurso | O que você recebe |
|---|---|
| **Fluxo de flash poll** | Enviar → definir audiência → pontuar → iterar. Um ciclo completo leva 1–3 minutos. Mude uma variável por vez para isolar o que faz a diferença, ou execute o mesmo brief com criativos diferentes para comparar sinais. A comparação A/B estruturada está planejada no [roteiro](#roadmap). |
| **Painel de cobertura, não pessoas falsas** | Até 25 personas (12 por padrão) cobrindo seus pontos de dor, interesses, familiaridade, sensibilidade a preço e postura de cético→receptivo — além de **especificidade relevante para a decisão**: cada persona recebe uma situação concreta, um trabalho a realizar, a alternativa atual, objeções, necessidades de prova e custo de mudança. Cada fato remonta ao seu brief (`supplied`) ou a uma inferência (`hypothesis + basis`). Sem nomes, sem histórias de vida, sem atributos sensíveis. |
| **Separação entre observação e interpretação** | Texto visível (exato), marca, alegações, CTA com citações de evidência e regiões da imagem — mantidos separados das leituras de tom/simbolismo/persuasão. Logotipo, preço ou CTA ausentes permanecem `unknown`, nunca são inventados. |
| **Rubricas estáveis de 1–5** | Um banco de dez rubricas — atenção, clareza, relevância, credibilidade, intenção de ação, saliência de marca, distinção, resposta emocional, memorabilidade e suficiência de informação —, cada uma com âncoras comportamentais; escolha até cinco por execução. A discordância amplia o intervalo em vez de diluí-lo na média; opiniões minoritárias sobrevivem à síntese por construção. |
| **Diversificação entre modelos** | Um pool opcional `ADTESTPRO_MODELS` rotaciona modelos entre personas durante a pontuação, para que os vieses de um único provedor não dominem todos os julgamentos. A extração de imagens usa um modelo de visão dedicado. Os modelos por chamada ficam registrados nos comprovantes. |
| **Comprovantes** | Cada execução registra IDs de modelo, hashes de prompt, uso de tokens, latência, reparos, avisos e revisão do código. A reprodução em cache é determinística bit a bit. |
| **Chaves do provedor e modelos auto-hospedados** | Na aba **Settings**, adicione / edite / ative / revele / exclua chaves do provedor nomeadas (cada uma com sua própria Base URL) e escolha o modelo principal, o pool de pontuação e o modelo de imagem nas caixas de seleção testadas. Os segredos ficam no `settings.local.json` ignorado pelo git (modo 0600) ou no chaveiro do seu sistema operacional; as chaves nunca são lidas do `.env`. |
| **Relatório visual + exportação em PDF** | Médias por dimensão classificadas (±1 sd), distribuições de avaliação, um mapa de calor persona×dimensão, um radar de perfil, composição do painel, sentimento dos temas, combinação de modelos e confiança da evidência — tudo em HTML/CSS puro, de modo que o **PDF** de um clique carrega os mesmos dados que a página. |
| **Interface profissional para operadores** | Formulário guiado de três etapas, prévia local da imagem, validação no nível do campo, estado pendente honesto, relatório pronto para decisão com distribuições e âncoras de evidência. Claro/escuro, acessível por teclado, sem dependências de CDN. |

<a id="how-it-works"></a>
## Como funciona — Flash Poll (painel de perguntas fixas)

```mermaid
flowchart TD
    A0{"Settings · provider ready?<br/>(active key + Base URL)"}
    A0 -->|"no"| S0["Settings page<br/>(add / edit / activate key)"]
    S0 --> A0
    A0 -->|"yes"| A["Brief + creative<br/>(form / API)"]
    A --> B{"P1 · validate<br/>(pure Python)"}
    B -->|"parse_brief, select_questions,<br/>verify_image"| C["P3 · build_coverage_matrix<br/>(pure Python)"]
    C --> D["P3 · generate_personas<br/>LLM: personas + repair"]
    D --> E{"P4 · validate_personas_deterministic<br/>(pure Python)"}
    E -->|"fail"| D
    E -->|"pass"| F["_llm_consistency_check<br/>LLM: consistency (advisory)"]
    F --> G["E3 · extract_ad<br/>LLM: extraction (image model)"]
    G --> H["S2 · collect_responses<br/>LLM: respond × N personas (parallel)"]
    H --> I{"S3 · aggregate<br/>(pure Python)"}
    I --> J["S4 · synthesize<br/>LLM: synthesize + repair"]
    J --> K["S5 · critic<br/>LLM: critic (audit only)"]
    K --> M["runs_store.record<br/>(SQLite + thumbnail)"]
    M --> L["Report + receipts<br/>(scores frozen before J)"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef ui fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class A0,S0 ui;
    class D,F,G,H,J,K llm;
    class B,C,E,I py;
```

As etapas azuis são chamadas de LLM limitadas (uma passagem de reparo cada, totalmente
rastreada); as etapas verdes são Python puro; as roxas são o portão de Settings/provedor. A
execução só começa quando há uma chave armazenada ativa (`/ready`); a etapa de agregação
congela as pontuações antes da síntese e da execução do crítico — o modelo pode contextualizar
os números, mas nunca movê-los. A verificação de consistência é apenas consultiva (avisa,
nunca bloqueia); o fan-out de respostas dispara N chamadas paralelas (4 por vez), cada uma
marcada com o modelo do seu pool. Toda execução terminal é então registrada no SQLite local
para o histórico.

**Resiliência.** Cada etapa de LLM é limitada a três chamadas ao provedor: se o modelo rejeitar
`json_schema`/`json_object`, o adaptador descarta o formato de resposta e ainda reserva um
reparo de esquema carregando o erro de validação. Saídas de extração levemente malformadas são
recuperadas (um valor sem evidência é rebaixado para `unknown` com um aviso visível) em vez de
derrubar toda a execução, e um modelo de imagem com falha é tentado novamente uma vez no
modelo principal. A geração de personas só regenera em falhas de restrição rígida — a ausência
de uma base de especificidade é um aviso, e os campos de cobertura são estampados a partir dos
slots. O acesso ao chaveiro é limitado para que um chaveiro bloqueado ou sem interface gráfica
nunca impeça a inicialização — defina `ADTESTPRO_DISABLE_KEYRING=1` para ignorá-lo
completamente.

<a id="quickstart"></a>
## Início rápido

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abra `http://localhost:8000/settings`, adicione sua chave do provedor e ative-a. Uma Base URL
em branco é resolvida para o **OpenRouter** (`https://openrouter.ai/api/v1`); use
`https://api.openai.com/v1` para uma chave direta do OpenAI. As chaves são armazenadas no
`settings.local.json` ignorado pelo git (modo 0600); chaves em `.env` não são lidas.

Os modelos também são escolhidos aqui, na seção **Models** da aba **Settings**: o modelo de
texto principal, um pool de pontuação opcional (as caixas de seleção testadas), o modelo de
imagem e o tempo limite por chamada — nenhum arquivo de ambiente é necessário.

Em seguida, abra `http://localhost:8000/`, preencha o brief, envie um PNG/JPEG (≤15MB), escolha
até 5 perguntas do banco de dez rubricas, defina o tamanho do painel e execute. `GET /ready`
informa `{"ready": true}` quando configurado; `GET /health` é a sonda de atividade offline.

Cada execução armazenada pode ser baixada como **PDF** na página do relatório ou na lista de
Runs — as mesmas seções, números e gráficos da página, diagramados para impressão. A exportação
em PDF usa WeasyPrint; ela precisa das bibliotecas de sistema pango/cairo (a imagem Docker as
instala; no macOS, `brew install pango`). Se estiverem ausentes, o botão fica oculto e a rota
retorna 503, então o aplicativo continua funcionando.

Docker é a forma recomendada de auto-hospedar: veja [Auto-hospedagem e segurança](#self-hosting).

<a id="configuration"></a>
## Configuração

| Variável | Obrigatória | Padrão | Finalidade |
|---|---|---|---|
| Chave do provedor | via UI | — | Adicionar/ativar em **Settings → Provider**; armazenada em `settings.local.json`, não lida do `.env` |
| Base URL | via UI | OpenRouter | Por chave em **Settings → Provider**; em branco é resolvida para `https://openrouter.ai/api/v1`. A variável de ambiente `ADTESTPRO_BASE_URL` se aplica apenas à CLI de benchmarks |
| `OPENAI_API_KEY` | não | — | Usada apenas por execuções ao vivo de `benchmarks/evaluate.py` e outros consumidores diretos de `llm.shared_client` |
| `ADTESTPRO_MODEL` | não | `openai/gpt-4o-mini` | ID do modelo principal (com capacidade de visão para extração). Defina em **Settings → Models** ou via ambiente; o OpenRouter usa IDs `vendor/model` |
| `ADTESTPRO_MODELS` | não | — | Pool separado por vírgulas, rotacionado entre personas durante a pontuação (a diversificação contra vieses). Escolha as caixas de seleção testadas em **Settings → Models**, ou via ambiente |
| `ADTESTPRO_IMAGE_MODEL` | não | modelo principal | Modelo de visão dedicado para a única chamada de extração de imagem; precisa aceitar entradas de imagem. Defina em **Settings → Models** ou via ambiente |
| `ADTESTPRO_MAX_CONCURRENCY` | não | `4` | Máximo de chamadas simultâneas ao provedor |
| `ADTESTPRO_TIMEOUT_S` | não | `60` | Tempo limite por chamada (defina 120+ para gerações estruturadas de ~6k tokens) |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | não | `300` | Orçamento total de tempo da execução |
| `ALLOWED_ORIGINS` | não | `http://localhost:8000,…` | Lista de permissões CORS |
| `ADTESTPRO_LOG_LEVEL` | não | `INFO` | Nível de log do terminal |
| `ADTESTPRO_DATA_DIR` | não | raiz do repositório | Onde ficam `settings.local.json`, `preferences.json` e `adtestpro.db`. O Docker define `/data`, um volume nomeado, para que as configurações e o histórico sobrevivam a reconstruções |
| `ADTESTPRO_DISABLE_KEYRING` | não | — | Defina como `1` para ignorar completamente o chaveiro do SO (sem interface gráfica/CI/chaveiros bloqueados); os segredos ficam no arquivo de configurações 0600 |
| `ADTESTPRO_REVISION` | não | — | Revisão do código estampada nos comprovantes quando o git não está disponível (contêineres) |

**Configuração de modelos** — definida na seção **Models** da aba **Settings**, ou via ambiente
(valores da UI têm precedência sobre o ambiente):

```bash
ADTESTPRO_MODEL=openai/gpt-4o-mini   # must be vision-capable
ADTESTPRO_MODELS=openai/gpt-4o-mini,anthropic/claude-sonnet-5,deepseek/deepseek-v4-flash
```

<a id="api"></a>
## API

```bash
curl -X POST http://localhost:8000/api/evaluations \
  -F product_description="Reusable water bottle" \
  -F campaign_objective="Test launch creative" \
  -F age_min=25 -F age_max=40 \
  -F location="Austin, USA" \
  -F interests="running, coffee" \
  -F pain_points="lack of time, plastic waste" \
  -F category_familiarity=casual \
  -F question_ids=attention,clarity \
  -F persona_count=12 \
  -F image=@ad.png
```

Retorna um único `EvaluationResult`: `status`, `brief`, `personas`, `extraction`,
`responses`, `scores.per_question` (média, mediana, desvio padrão, distribuição, discordância),
`themes`, `recommendations`, `uncertainty` e um `trace` completo das chamadas ao provedor.
O cabeçalho opcional `Idempotency-Key` permite repetir com segurança. Contratos completos:
`/openapi.json`, documentação interativa em `/docs`.

Custo: ~$0.05–0.15 por uma execução de 12 personas × 3 perguntas; o valor escala com o tamanho
do painel e o número de perguntas.

<a id="self-hosting"></a>
## Auto-hospedagem e segurança

### Docker

**Com Docker Compose (recomendado):**

```bash
# build and run (foreground — watch logs; Ctrl-C to stop)
docker compose up --build

# or run detached
docker compose up --build -d
open http://localhost:8000/settings   # add key → then http://localhost:8000/

# verify
curl localhost:8000/health           # {"status":"healthy"}
curl localhost:8000/ready            # {"ready":true} when a key is active

# logs / stop
docker compose logs -f
docker compose down                  # stop; data stays in volume adtestpro-data
docker compose down -v               # stop and wipe settings/history (danger)
```

**Com Docker puro (sem compose):**

```bash
docker build -t adtestpro .

docker run -d --name adtestpro \
  -p 8000:8000 \
  -v adtestpro-data:/data \
  -e ADTESTPRO_DATA_DIR=/data \
  --restart unless-stopped \
  adtestpro

# optional .env overrides (rare — provider keys are usually set in the UI):
# docker run -d --name adtestpro -p 8000:8000 -v adtestpro-data:/data \
#   -e ADTESTPRO_DATA_DIR=/data --env-file .env adtestpro

# after a code change
docker build -t adtestpro . && docker rm -f adtestpro && \
docker run -d --name adtestpro -p 8000:8000 -v adtestpro-data:/data \
  -e ADTESTPRO_DATA_DIR=/data adtestpro
```

O Docker persiste configurações, entradas lembradas e histórico de execuções no volume nomeado
`adtestpro-data` (montado em `/data`), então reconstruções não redefinem sua configuração. O
formulário de avaliação lembra seu brief, tamanho do painel e escolhas de perguntas entre
execuções (a imagem enviada nunca é salva); use **Clear saved inputs** para esquecê-los.

### Settings e histórico de execuções

- **Settings** (barra de navegação) — seções **Provider** e **Models**: gerencie chaves de
  provedor nomeadas (**adicionar / editar / ativar / revelar / excluir**), cada uma com sua
  própria Base URL; na mesma página, escolha o modelo de texto principal, um pool de pontuação
  opcional (apenas modelos testados), o modelo de imagem e o tempo limite por chamada — além de
  um teste de conexão com um clique na chave ativa. Os segredos são armazenados no
  `settings.local.json` ignorado pelo git (modo 0600) por padrão, ou no **chaveiro do sistema
  operacional** (Keychain / Credential Manager / Secret Service) quando essa opção está ativada
  e o pacote `keyring` está instalado. As chaves do provedor nunca são lidas do `.env`; esse
  caminho de ambiente permanece para a CLI de benchmarks.
- **Runs** (barra de navegação): toda avaliação terminal — navegador ou API, sucesso ou
  falha — é registrada no SQLite local (`data/adtestpro.db`, apenas biblioteca padrão) com o
  relatório completo e a miniatura. As chaves nunca são armazenadas.
- **Uma avaliação por vez.** Enquanto uma execução está ativa, toda visita a `/` é
  redirecionada para `/runs/{id}/live` — etapa, personas que responderam e uma barra de
  progresso. Sair ou fechar a aba não perde a execução; ela continua no servidor e é registrada
  na conclusão. Um segundo envio é redirecionado (navegador) ou rejeitado com `409` (API). As
  execuções via API ocupam o mesmo slot, então UI e API nunca rodam juntas.
- Premissa de usuário único: o AdTestPro é auto-hospedado e de usuário único, sem camada de
  autenticação; configurações e histórico são globais do servidor, então usuários concorrentes
  os compartilhariam — o isolamento multiusuário exige autenticação e está fora do escopo.

### Notas de segurança

Nunca faça commit de `.env` nem de `settings.local.json`. As chaves do provedor pertencem à UI
de Settings: armazenadas em `settings.local.json` (modo 0600) ou, quando ativado, no chaveiro do
sistema operacional — não lidas do ambiente. O aplicativo nunca registra chaves, prompts,
imagens ou perfis de personas — os logs de execução carregam exclusivamente IDs, tempos por
etapa e contagens de tokens.

### Aquisição e licenciamento

O AdTestPro tem **licença dupla**: código aberto sob **GPLv3**, ou uma **licença comercial**
(por desenvolvedor / equipe / organização) para uso proprietário. Veja
[Licença](#license) para os termos exatos e detalhes de contato.

<a id="benchmarks-rigor"></a>
## Benchmarks e rigor

- `benchmarks/README.md` — protocolos PersonaBench / AdExtract-60 / AdScore-24, limiares de
  aprovação e o que está bloqueado por dados humanos
- `benchmarks/evaluate.py` — métricas + reprodução determinística (`replay-cached`, `replay-fresh`)
  + a ablação de personas genéricas vs. específicas (`specificity --brief … --image …`)
- 229 testes offline (`pytest tests/`) executam o pipeline completo em fixtures sem rede

<a id="research-grounding"></a>
## Base de pesquisa

**Especificidade das personas.** As personas são tornadas *relevantes para a decisão* — situação
concreta, objeções, necessidades de prova, custo de mudança — em vez de decorativas. Isso segue
a evidência: agentes fundamentados em autorrelatos ricos alcançam 82–86% da consistência
teste–reteste dos próprios participantes, contra **74% apenas com dados demográficos**, mas os
ganhos **se estabilizam** uma vez que há evidência suficiente do domínio (Park et al., 2024); e
condicionar a histórias sociodemográficas detalhadas e *reais* reproduz as distribuições de
resposta de subgrupos humanos, enquanto detalhes não fundamentados correm o risco de amplificar
estereótipos (Argyle et al., 2022/23). Portanto, a especificidade é um **mecanismo de
diferenciação fundamentado no brief**, não uma alegação de representatividade — o painel continua
sendo um painel de cobertura, e a ablação genérico-vs-específico (`benchmarks/evaluate.py
specificity`) mede se ela realmente aumenta a dispersão de respostas e a utilização de atributos.
As verificações de especificidade são **avisos consultivos** (nunca rejeitam uma execução), e a
cobertura de dor/interesse é **estampada no servidor a partir dos slots de cobertura**, então
paráfrases ou erros de digitação no brief não podem invalidar um painel que de outra forma é bom.

<details>
<summary><strong>Acadêmico (mais citados primeiro)</strong></summary>

1. Generative Agents (Park et al., Stanford/Google, UIST'23) — sociedade de 25 agentes — <https://arxiv.org/abs/2304.03442>
2. Out of One, Many / Silicon Samples (Argyle et al., 2022/23) — modelo para condicionamento de personas — <https://arxiv.org/abs/2209.06899>
3. Automatic Understanding of Image/Video Ads (Hussain et al., CVPR'17) — benchmark Pitt Ads 64k — <https://people.cs.pitt.edu/~kovashka/ads/>
4. Generative Agent Simulations of 1,000 People (Stanford, 2024) — <https://arxiv.org/abs/2411.10109>
5. Persuasion Strategies in Ads (AAAI'23) — <https://doi.org/10.1609/aaai.v37i1.25076>
6. Focus Agent: LLM Virtual Focus Group (2024) — <https://arxiv.org/html/2409.01907>
7. ADVI-SOR (ACL Industry'26) — <https://aclanthology.org/2026.acl-industry.28.pdf>
8. TRADE (ACL'24) — <https://aclanthology.org/2024.acl-short.77.pdf>

</details>

<details>
<summary><strong>Indústria / popular</strong></summary>

9. Microsoft TinyTroupe — <https://github.com/microsoft/TinyTroupe>
10. I Asked 100 AI Agents to Judge an Ad (Every.to, 2025) — <https://every.to/also-true-for-humans/how-i-made-ai-think-like-a-focus-group>
11. Evidenza / Toluna Instant / SyntheticUsers + FishDog — <https://www.evidenza.ai/>
12. your-ai-focus-group (OSS near-clone) — <https://github.com/shagghiesuperstar/your-ai-focus-group>

</details>

<a id="roadmap"></a>
## Roteiro

| Recurso | Status |
|---|---|
| Painel de cobertura, extração, pontuação por rubrica, síntese, crítico | **Disponível** |
| Tipos de criativos estáticos: anúncio de imagem, banner de display (escala de slot), composição de design | **Disponível** |
| GIF / vídeo curto (quadros amostrados, apenas visual) | Planejado |
| Tamanho de painel definido pelo usuário (1–25) | **Disponível** |
| Diversificação multimodelo contra vieses | **Disponível** |
| Execuções salvas / histórico / URLs de relatórios compartilháveis | **Disponível** |
| Comparação A/B de criativos lado a lado | Planejado — execute o mesmo brief com dois criativos, compare pontuações, distribuições e evidências em uma única visualização |
| Endpoint de API de flash poll | Planejado — `POST /api/flash` retorna pontuações sem a UI, para integração em pipelines de CI/CD ou de construção de anúncios |
| Calibração com painel humano para os gates de benchmark | **Bloqueado por dados humanos** |

<a id="team"></a>
## Equipe de desenvolvimento OpenCode

Este repositório inclui uma equipe OpenCode local ao projeto para trabalho de desenvolvimento
delimitado:

```text
/team Audit the v2 branch and propose the next implementation task
/team Add a regression test for the active-run 409 response
```

O líder da equipe coordena um planejador somente leitura, engenheiros isolados, um revisor
somente leitura e um integrador. As mudanças candidatas ficam no diretório ignorado
`.adtestpro-team/worktrees/`; o worktree principal permanece limpo até você aprovar um merge.
Contratos e evidências são armazenados em `.adtestpro-team/runs/`. Faça commit da configuração
antes da primeira execução; o líder se recusa a começar de um worktree sujo.

O gate padrão é a suíte de CI offline mais a compilação de bytecode. Chamadas ao vivo a
provedores, benchmarks novos e gates de dados humanos permanecem manuais. Agentes da equipe não
podem fazer merge, push, tag ou release; caminhos de segredos são negados e o acesso ao shell é
restrito a uma lista de permissões estreita.

## Contribuição

Issues e PRs são bem-vindos. Mantenha o tom de rótulo honesto do projeto: sem alegações
infladas, e todo novo comportamento de pontuação vem com testes offline.

<a id="license"></a>
## Licença

O AdTestPro tem **licença dupla**:

- **Código aberto** — [GNU GPLv3](LICENSE). Livre para usar, modificar e auto-hospedar se o seu
  projeto também for publicado sob uma licença compatível com a GPLv3.
- **Comercial** — necessária para produtos proprietários, sites, projetos e aplicações
  comerciais em que você mantém o código-fonte privado, incluindo produtos que você vende. Há
  níveis por desenvolvedor, por equipe e por organização em
  <https://adtestpro.com/license> ou via support@adtestpro.com.

<a id="cta"></a>
## Comece a triar em minutos, não em semanas

Clone o repositório, execute o Início rápido, adicione uma chave do provedor em **Settings** e
teste seu próximo criativo com uma audiência sintética. É código aberto e auto-hospedado, então
você pode experimentar todo o fluxo antes de se comprometer com um painel humano — ou com uma
licença comercial.

<p align="center">
  <a href="#quickstart"><strong>Começar →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">Leia um relatório de exemplo</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">Deixe uma estrela</a>
</p>

Copyright (c) 2026 Ananya Pathak. Todos os direitos reservados.
