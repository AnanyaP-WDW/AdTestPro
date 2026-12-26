<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — testes sintéticos para criativos publicitários" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>Testes sintéticos para criativos publicitários — um sinal rápido e honesto
  de triagem antes de contratar pesquisa com humanos.</strong>
</p>

<p align="center">
  Avalie anúncios, banners e layouts contra um painel de cobertura de 1–25 personas de IA,
  receba pontuações determinísticas ligadas a evidências em rubricas estáveis e exporte um
  relatório PDF pronto para impressão. Auto-hospedado, com suas próprias chaves de API.
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-1e4bc8" alt="Licença: GPLv3 ou comercial"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"></a>
  <a href="#self-hosting"><img src="https://img.shields.io/badge/docker-ready-2496ed" alt="Pronto para Docker"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="Construído com FastAPI"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers"><img src="https://img.shields.io/github/stars/AnanyaP-WDW/AdTestPro?style=flat&color=1e4bc8" alt="Estrelas no GitHub"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es-ES.md">Español</a> ·
  <a href="README.pt-BR.md"><strong>Português (Brasil)</strong></a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://adtest.pro/"><strong>Site</strong></a> ·
  <a href="https://docs.adtest.pro/"><strong>Documentação</strong></a> ·
  <a href="#see-it-in-action"><strong>Veja em ação</strong></a> ·
  <a href="#quickstart"><strong>Início rápido</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf"><strong>Relatório de exemplo (PDF)</strong></a> ·
  <a href="#license"><strong>Licença</strong></a>
</p>

> **Rótulo honesto.** O AdTestPro produz avaliações de anúncios válidas por esquema e
> ligadas a evidências. É um sinal experimental de triagem criativa — não substitui
> pesquisa humana — e não faz promessas de CTR, vendas ou ganho causal.

[Veja em ação](#see-it-in-action) · [Por que AdTestPro?](#why-adtestpro) · [O que você recebe](#what-you-get) · [Como funciona](#how-it-works) · [Início rápido](#quickstart) · [Configuração](#configuration) · [API](#api) · [Auto-hospedagem e segurança](#self-hosting) · [Benchmarks e rigor](#benchmarks-rigor) · [Pesquisa](#research-grounding) · [Roadmap](#roadmap) · [Contribuir](#contributing) · [Licença](#license)

<a id="see-it-in-action"></a>
## Veja em ação

Cada execução gera um relatório pronto para decisão: médias por dimensão (±1 DP),
distribuições de notas, mapa de calor persona×dimensão, radar de perfil, temas do público,
recomendações práticas, extração de observação/interpretação e exportação em **PDF** com um clique.

![Relatório de avaliação do AdTestPro com KPIs, pontuações por dimensão e ações recomendadas](assets/screenshot-report.png)

Quer ver saídas reais de 25 personas antes de instalar? Abra um PDF completo:
- **[Instantly — prospecção automatizada (PDF, painel de 25 personas)](examples/instantly-automated-outreach.pdf)**
- **[Orçamentos de reforma com IA (PDF, painel de 25 personas)](examples/ai-remodelling-estimates.pdf)**

### Fluxo de triagem em três etapas

| 1. Brief guiado e prévia local | 2. Banco de 10 rubricas | 3. Progresso ao vivo (seguro ao fechar) |
|---|---|---|
| Envie um anúncio, banner ou layout com prévia local instantânea, ou clique em **Load sample brief** para testar um brief pronto em segundos. | Escolha até 5 dimensões em um banco de dez rubricas 1–5 ancoradas e defina de 1 a 25 personas. | Acompanhe etapas e personas respondidas em tempo real no servidor — fechar a aba nunca perde a execução. |
| ![Brief guiado com prévia local de imagem](assets/screenshot-brief.png) | ![Configuração com banco de 10 rubricas e tamanho do painel](assets/screenshot-research-setup.png) | ![Progresso da avaliação ao vivo](assets/screenshot-live.png) |

<a id="why-adtestpro"></a>
## Por que usar o AdTestPro em vez de colar o anúncio no ChatGPT?

Pesquisa humana é o padrão-ouro, mas leva semanas e custa caro. Colar o anúncio em um chat
é imediato, mas gera respostas bajuladoras e instáveis. O AdTestPro fica no meio:

| Falha em prompts avulsos | Como o AdTestPro resolve |
|---|---|
| **O modelo inventa ou suaviza notas** | Personas respondem de forma independente em rubricas 1–5; **Python puro calcula e congela** médias, medianas, DP, distribuições e discordâncias antes da síntese. |
| **Vieses de um único fornecedor** | **Hedge multimodelo** opcional (`ADTESTPRO_MODELS`) alterna personas entre fornecedores (OpenAI, Anthropic, DeepSeek, Zhipu) e registra o modelo por chamada. |
| **Alucinação de preços, logos ou CTAs** | Separação estrita **observação vs. interpretação**: texto visível, marca e CTA exigem citações com região da imagem; o que falta permanece `unknown`. |
| **Médias escondem objeções críticas** | Discordância amplia a faixa e aciona alertas explícitos; **visões minoritárias sobrevivem à síntese por construção**. |
| **Sem auditoria nem reprodutibilidade** | Cada execução salva modelos, hashes de prompts, tokens, latência e revisão de código no SQLite local (`adtestpro.db`) com exportação PDF em um clique. |

<a id="what-you-get"></a>
## O que você recebe

| Recurso | Detalhes |
|---|---|
| **Fluxo flash-poll** | Envie → defina o público → pontue → itere em 1–3 minutos. Suporta **anúncios de imagem**, **banners** e **layouts estáticos**. |
| **Painel de cobertura, não pessoas falsas** | 1–25 personas (padrão 12) cobrindo dores, interesses, familiaridade, sensibilidade a preço e postura (cética→receptiva), com situação concreta, objeções e provas necessárias. Sem nomes falsos nem atributos sensíveis. |
| **Rubricas estáveis 1–5** | Banco com dez rubricas ancoradas: *atenção, clareza, relevância, credibilidade, intenção de ação, saliência de marca, diferenciação, resposta emocional, memorabilidade e suficiência de informação* (até 5 por execução). |
| **Hedge multimodelo** | Rotação de modelos por persona (`ADTESTPRO_MODELS`) + modelo de visão dedicado (`ADTESTPRO_IMAGE_MODEL`) para extração da imagem. |
| **Chaves e provedores auto-hospedados** | Gerencie múltiplas chaves em **Settings** (OpenRouter padrão, OpenAI direto ou endpoints locais como Ollama). Armazenadas em `settings.local.json` (`0600`) ou no chaveiro do sistema. |
| **Relatório visual + PDF** | Médias ordenadas (±1 DP), distribuições, mapa de calor, radar, composição do painel e confiança de evidência — tudo em HTML/CSS puro para paridade total no PDF. |
| **Interface sem CDN** | Tema claro/escuro, acessível por teclado, prévia local, botão **Load sample brief** e zero trackers externos. |

<a id="how-it-works"></a>
## Como funciona — Pipeline Flash Poll

```mermaid
flowchart TD
    A0{"Settings · provedor pronto?<br/>(chave ativa + Base URL)"}
    A0 -->|"não"| S0["Página Settings<br/>(adicionar / editar / ativar chave)"]
    S0 --> A0
    A0 -->|"sim"| A["Brief + criativo<br/>(formulário / API)"]
    A --> B{"P1 · validar<br/>(Python puro)"}
    B -->|"parse_brief, select_questions,<br/>verify_creative"| C["P3 · build_coverage_matrix<br/>(Python puro)"]
    C --> D["P3 · generate_personas<br/>LLM: personas + reparo"]
    D --> E{"P4 · validate_personas_deterministic<br/>(Python puro)"}
    E -->|"falha"| D
    E -->|"passa"| F["_llm_consistency_check<br/>LLM: consistência (aviso)"]
    F --> G["E3 · extract_ad<br/>LLM: extração (modelo visão)"]
    G --> H["S2 · collect_responses<br/>LLM: respond × N personas (paralelo)"]
    H --> I{"S3 · aggregate<br/>(Python puro)"}
    I --> J["S4 · synthesize<br/>LLM: síntese + reparo"]
    J --> K["S5 · critic<br/>LLM: crítico (apenas auditoria)"]
    K --> M["runs_store.record<br/>(SQLite + miniatura)"]
    M --> L["Relatório + PDF + recibos<br/>(notas congeladas antes de J)"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef ui fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class A0,S0 ui;
    class D,F,G,H,J,K llm;
    class B,C,E,I py;
```

<a id="quickstart"></a>
## Início rápido

### Opção 1: Docker Compose (recomendado)

Já inclui bibliotecas do WeasyPrint para PDF e persiste configurações e histórico no volume `adtestpro-data`:

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
docker compose up --build
```

*(Para desenvolvimento local com hot reload, execute `make dev`.)*

### Opção 2: Python local (`venv`)

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

*(PDF local usa WeasyPrint e precisa de Pango/Cairo: `brew install pango` no macOS ou `apt-get install libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi8` no Debian/Ubuntu.)*

### Configure e rode sua primeira avaliação

1. Acesse `http://localhost:8000/settings`, adicione sua chave de API e clique em **Test connection** (Base URL em branco usa **OpenRouter**; inclui predefinições para **OpenAI** e **Ollama** local).
2. Acesse `http://localhost:8000/`, envie um PNG/JPEG (≤15 MB), preencha o brief (ou clique em **Load sample brief**), escolha até 5 rubricas e execute.
3. Verifique a saúde a qualquer momento: `GET /health` e `GET /ready`.

<a id="configuration"></a>
## Configuração

| Variável | Obrigatória | Padrão | Finalidade |
|---|---|---|---|
| Chave de provedor | via UI | — | Gerenciada em **Settings → Provider** (`settings.local.json` modo `0600` ou chaveiro do SO); não lida do `.env` |
| Base URL | via UI | OpenRouter | Por chave em **Settings → Provider**; em branco resolve para `https://openrouter.ai/api/v1` |
| `ADTESTPRO_AUTH_TOKEN` | não | — | Segredo compartilhado para HTTP Basic (navegador) e `Authorization: Bearer` (API). **Defina antes de expor além do localhost** |
| `ADTESTPRO_MODEL` | não | `openai/gpt-4o-mini` | Modelo principal (com suporte a visão para extração) |
| `ADTESTPRO_MODELS` | não | — | Pool separado por vírgulas rotacionado por persona |
| `ADTESTPRO_IMAGE_MODEL` | não | modelo principal | Modelo de visão dedicado para extração da imagem |
| `ADTESTPRO_MAX_CONCURRENCY` | não | `4` | Máximo de chamadas simultâneas |
| `ADTESTPRO_TIMEOUT_S` | não | `60` | Timeout por chamada (segundos) |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | não | `300` | Orçamento total de execução (segundos) |
| `ALLOWED_ORIGINS` | não | `http://localhost:8000,…` | Lista CORS permitida |
| `ADTESTPRO_LOG_LEVEL` | não | `INFO` | Nível de log no terminal |
| `ADTESTPRO_DATA_DIR` | não | raiz do repo | Diretório de `settings.local.json`, `preferences.json` e `adtestpro.db` (Docker usa `/data`) |
| `ADTESTPRO_DISABLE_KEYRING` | não | — | Defina `1` para desativar o chaveiro do SO (headless/Docker/CI) |
| `ADTESTPRO_REVISION` | não | — | Revisão de código gravada nos recibos em contêineres |
| `OPENAI_API_KEY` | não | — | Usada apenas pelo CLI `benchmarks/evaluate.py` |

<a id="api"></a>
## API

```bash
curl -X POST http://localhost:8000/api/evaluations \
  -F product_description="Garrafa térmica reutilizável" \
  -F campaign_objective="Testar criativo de lançamento" \
  -F age_min=25 -F age_max=40 \
  -F location="São Paulo, Brasil" \
  -F interests="corrida, café" \
  -F pain_points="falta de tempo, lixo plástico" \
  -F category_familiarity=casual \
  -F question_ids=attention,clarity,relevance \
  -F persona_count=12 \
  -F image=@ad.png
```

Retorna um único JSON `EvaluationResult` com notas, temas, recomendações e rastreamento completo. Documentação OpenAPI interativa em `/docs`. Custo típico: **~$0.05–0.15** por execução de 12 personas × 3 perguntas.

<a id="self-hosting"></a>
## Auto-hospedagem e segurança

- **Somente loopback por padrão**: `docker-compose.yml` vincula `127.0.0.1:8000:8000`.
- **Autenticação por token compartilhado**: defina `ADTESTPRO_AUTH_TOKEN` antes de expor além do localhost (HTTP Basic no navegador ou `Bearer` na API; `/health` permanece aberto).
- **Proteção CSRF e cabeçalhos**: verificação same-origin (`Origin`/`Host` e `Sec-Fetch-Site`), CSP estrito, `X-Frame-Options: DENY`, `nosniff`, `no-referrer` e `Cache-Control: no-store`.
- **Uma execução por vez**: histórico armazenado em `adtestpro.db` dentro de `ADTESTPRO_DATA_DIR`; chaves e imagens nunca entram nos logs. Veja [SECURITY.md](SECURITY.md) para relatos de vulnerabilidades.

<a id="benchmarks-rigor"></a>
## Benchmarks e rigor

- [`benchmarks/README.md`](benchmarks/README.md) — protocolos PersonaBench / AdExtract-60 / AdScore-24 e metas bloqueadas por dados humanos
- [`benchmarks/evaluate.py`](benchmarks/evaluate.py) — métricas, replay em cache bit-a-bit (`replay-cached`), estabilidade (`replay-fresh`) e ablação de especificidade (`specificity`)
- **240 testes offline** (`python -m pytest tests/ -q`) cobrem pipeline, API, segurança, relatórios e exportação PDF sem rede

<a id="research-grounding"></a>
## Base de pesquisa

As personas recebem contexto orientado à decisão (situação, alternativa atual, objeções, necessidades de prova e custo de troca) fundamentado em Park et al. (2024) e Argyle et al. (2022/23), servindo como mecanismo de diferenciação ancorado ao brief e não como amostra populacional representativa.

<a id="roadmap"></a>
## Roadmap

| Capacidade | Status |
|---|---|
| Painel de cobertura, extração, 10 rubricas, síntese e crítico | **Entregue** |
| Criativos estáticos: imagem, banner e layout | **Entregue** |
| Tamanho de painel 1–25 e hedge multimodelo | **Entregue** |
| Histórico salvo, progresso ao vivo e exportação PDF | **Entregue** |
| Comparação A/B lado a lado | Planejado |
| GIF / vídeo curto (quadros amostrados) | Planejado |
| Endpoint headless `POST /api/flash` para CI/CD | Planejado |
| Calibração com painel humano | **Bloqueado por dados humanos** |

<a id="contributing"></a>
## Contribuir

Issues e pull requests são bem-vindos! Consulte [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) e [CHANGELOG.md](CHANGELOG.md). Mantenha o tom honesto do projeto e inclua testes offline em cada mudança.

<a id="license"></a>
## Licença

O AdTestPro possui **licenciamento duplo**:

- **Código aberto** — [GNU GPLv3](LICENSE). Gratuito para usar, modificar e auto-hospedar se o seu trabalho derivado distribuído também adotar licença compatível com GPLv3.
- **Comercial** — necessário para produtos proprietários ou uso comercial fechado. Consulte [COMMERCIAL_LICENSE.md](COMMERCIAL_LICENSE.md), <https://adtest.pro/license> ou <support@adtestpro.com>.

<p align="center">
  <a href="#quickstart"><strong>Começar agora →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">Ler relatório de exemplo</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">Dar uma estrela no GitHub</a>
</p>

Copyright (c) 2026 Ananya Pathak. Todos os direitos reservados.
