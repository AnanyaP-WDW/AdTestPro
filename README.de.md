<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — synthetische Tests für Ad-Creatives" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>Synthetische Tests für Ad-Creatives — ein schnelles, ehrliches Screening-Signal,
  bevor Sie menschliche Forschung beauftragen.</strong>
</p>

<p align="center">
  Prüfen Sie Anzeigen, Display-Banner und Design-Entwürfe gegen ein Coverage-Panel aus 1–25 KI-Personas,
  erhalten Sie deterministische, evidenzverknüpfte Bewertungen auf stabilen Rubriken und exportieren Sie
  einen druckfertigen PDF-Bericht. Selbst gehostet, mit Ihren eigenen Provider-Schlüsseln.
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-1e4bc8" alt="Lizenz: GPLv3 oder kommerziell"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"></a>
  <a href="#self-hosting"><img src="https://img.shields.io/badge/docker-ready-2496ed" alt="Docker-ready"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="Mit FastAPI gebaut"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers"><img src="https://img.shields.io/github/stars/AnanyaP-WDW/AdTestPro?style=flat&color=1e4bc8" alt="GitHub-Sterne"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es-ES.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.de.md"><strong>Deutsch</strong></a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://adtest.pro/"><strong>Website</strong></a> ·
  <a href="https://docs.adtest.pro/"><strong>Dokumentation</strong></a> ·
  <a href="#see-it-in-action"><strong>Im Einsatz sehen</strong></a> ·
  <a href="#quickstart"><strong>Schnellstart</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf"><strong>Beispielbericht (PDF)</strong></a> ·
  <a href="#license"><strong>Lizenz</strong></a>
</p>

> **Ehrlicher Hinweis.** AdTestPro erzeugt schema-gültige, evidenzverknüpfte Anzeigenbewertungen.
> Es ist ein experimentelles Creative-Screening-Signal — kein Ersatz für menschliche
> Forschung — und macht keine Aussagen zu CTR, Umsatz oder kausalem Lift.

[Im Einsatz sehen](#see-it-in-action) · [Warum AdTestPro?](#why-adtestpro) · [Das erhalten Sie](#what-you-get) · [So funktioniert es](#how-it-works) · [Schnellstart](#quickstart) · [Konfiguration](#configuration) · [API](#api) · [Selbst-Hosting &amp; Sicherheit](#self-hosting) · [Benchmarks &amp; Rigor](#benchmarks-rigor) · [Forschung](#research-grounding) · [Roadmap](#roadmap) · [Mitwirken](#contributing) · [Lizenz](#license)

<a id="see-it-in-action"></a>
## Im Einsatz sehen

Jeder Durchlauf liefert einen entscheidungsreifen Bericht — sortierte Dimensionsmittelwerte (±1 SD),
Bewertungsverteilungen, Persona×Dimensions-Heatmap, Profil-Radar, Zielgruppenthemen, konkrete
Empfehlungen, strukturierte Beobachtungs-/Interpretationsextraktion und **PDF-Export** mit einem Klick.

![AdTestPro-Evaluationsbericht mit KPIs, Dimensionswerten und nächsten Schritten](assets/screenshot-report.png)

Möchten Sie vollständige 25-Persona-Berichte vor der Installation prüfen? Öffnen Sie ein echtes PDF:
- **[Instantly — automatisierte Ansprache (PDF, 25-Persona-Panel)](examples/instantly-automated-outreach.pdf)**
- **[KI-Renovierungsschätzungen (PDF, 25-Persona-Panel)](examples/ai-remodelling-estimates.pdf)**

### Dreistufiger Screening-Workflow

| 1. Geführtes Brief &amp; Vorschau | 2. 10-Rubriken-Setup | 3. Live-Fortschritt (Tab-sicher) |
|---|---|---|
| Laden Sie eine Anzeige, ein Banner oder einen Entwurf mit sofortiger lokaler Vorschau hoch oder nutzen Sie **Load sample brief** für einen Schnellstart. | Wählen Sie bis zu 5 Dimensionen aus zehn verankerten 1–5-Rubriken und legen Sie eine Panelgröße von 1 bis 25 Personas fest. | Verfolgen Sie Phasen und beantwortete Personas live — das Schließen oder Neuladen des Tabs verliert den Lauf nie. |
| ![Geführtes Brief mit lokaler Bildvorschau](assets/screenshot-brief.png) | ![Forschungs-Setup mit 10 Rubriken und Panelgröße](assets/screenshot-research-setup.png) | ![Live-Fortschrittsansicht der Evaluation](assets/screenshot-live.png) |

<a id="why-adtestpro"></a>
## Warum AdTestPro statt die Anzeige einfach in ChatGPT einzufügen?

Menschliche Forschung ist der Goldstandard, dauert aber Wochen und kostet Tausende. Eine Anzeige
in einen Chat einzufügen ist sofort möglich, liefert aber gefälliges, unkalibriertes Feedback.
AdTestPro schließt die Lücke:

| Problem bei Ad-hoc-LLM-Prompts | Wie AdTestPro es löst |
|---|---|
| **Das Modell erfindet oder glättet Zahlen** | Personas antworten unabhängig auf verankerten 1–5-Rubriken; **reines Python berechnet und friert** Mittelwerte, Mediane, SDs, Verteilungen und Uneinigkeit vor der Synthese ein. |
| **Ein einzelner Anbieter dominiert** | Optionaler **Multi-Model-Debias-Hedge** (`ADTESTPRO_MODELS`) rotiert Personas über Anbieter (OpenAI, Anthropic, DeepSeek, Zhipu) und dokumentiert jedes Modell. |
| **Halluzinierte Preise, Logos oder CTAs** | Strikte Trennung von **Beobachtung vs. Interpretation**: sichtbarer Text, Marke und CTA erfordern Bildregion-Zitate; Fehlendes bleibt `unknown`. |
| **Mittelwerte verdecken starke Einwände** | Uneinigkeit verbreitert die Spanne und setzt explizite Warnungen; **Minderheitsmeinungen überleben die Synthese per Konstruktion**. |
| **Keine Nachvollziehbarkeit** | Jeder Lauf speichert Modelle, Prompt-Hashes, Tokens, Latenz und Code-Revision in lokalem SQLite (`adtestpro.db`) mit PDF-Export per Klick. |

<a id="what-you-get"></a>
## Das erhalten Sie

| Funktion | Details |
|---|---|
| **Flash-Poll-Workflow** | Hochladen → Zielgruppe definieren → bewerten → iterieren in 1–3 Minuten. Unterstützt **Bildanzeigen**, **Display-Banner** und **Design-Comps**. |
| **Coverage-Panel statt Fake-Personen** | 1–25 Personas (Standard 12) über Pain Points, Interessen, Vertrautheit, Preissensitivität und Haltung (skeptisch→aufgeschlossen) mit konkreter Situation, Einwänden und Beweisbedarf. Keine erfundenen Namen, keine sensiblen Attribute. |
| **Stabile 1–5-Rubriken** | Zehn verankerte Rubriken: *Aufmerksamkeit, Klarheit, Relevanz, Glaubwürdigkeit, Handlungsabsicht, Markenpräsenz, Eigenständigkeit, emotionale Reaktion, Erinnerbarkeit, Informationsgehalt* (bis zu 5 pro Lauf). |
| **Multi-Model-Hedge** | Modellrotation pro Persona (`ADTESTPRO_MODELS`) plus dediziertes Vision-Modell (`ADTESTPRO_IMAGE_MODEL`) für die Bildextraktion. |
| **Selbst gehostete Schlüssel &amp; Provider** | Verwalten Sie mehrere benannte Schlüssel unter **Settings** (Standard OpenRouter, OpenAI direkt oder lokale Endpunkte wie Ollama). Gespeichert in `settings.local.json` (`0600`) oder im OS-Schlüsselbund. |
| **Visueller Bericht + PDF** | Sortierte Mittelwerte (±1 SD), Verteilungen, Heatmap, Radar, Panel-Zusammensetzung und Evidenz-Konfidenz — reines HTML/CSS für 1:1-PDF-Parität. |
| **Zero-CDN-Oberfläche** | Hell-/Dunkelmodus, Tastaturbedienung, lokale Vorschau, **Load sample brief**, keine externen CDNs oder Tracker. |

<a id="how-it-works"></a>
## So funktioniert es — Flash-Poll-Pipeline

```mermaid
flowchart TD
    A0{"Settings · Provider bereit?<br/>(aktiver Schlüssel + Base URL)"}
    A0 -->|"nein"| S0["Settings-Seite<br/>(Schlüssel hinzufügen / aktivieren)"]
    S0 --> A0
    A0 -->|"ja"| A["Brief + Creative<br/>(Formular / API)"]
    A --> B{"P1 · validieren<br/>(reines Python)"}
    B -->|"parse_brief, select_questions,<br/>verify_creative"| C["P3 · build_coverage_matrix<br/>(reines Python)"]
    C --> D["P3 · generate_personas<br/>LLM: Personas + Reparatur"]
    D --> E{"P4 · validate_personas_deterministic<br/>(reines Python)"}
    E -->|"fehlgeschlagen"| D
    E -->|"bestanden"| F["_llm_consistency_check<br/>LLM: Konsistenz (Hinweis)"]
    F --> G["E3 · extract_ad<br/>LLM: Extraktion (Vision-Modell)"]
    G --> H["S2 · collect_responses<br/>LLM: respond × N Personas (parallel)"]
    H --> I{"S3 · aggregate<br/>(reines Python)"}
    I --> J["S4 · synthesize<br/>LLM: Synthese + Reparatur"]
    J --> K["S5 · critic<br/>LLM: Kritiker (nur Audit)"]
    K --> M["runs_store.record<br/>(SQLite + Vorschaubild)"]
    M --> L["Bericht + PDF + Belege<br/>(Werte vor J eingefroren)"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef ui fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class A0,S0 ui;
    class D,F,G,H,J,K llm;
    class B,C,E,I py;
```

<a id="quickstart"></a>
## Schnellstart

### Option 1: Docker Compose (empfohlen)

Enthält WeasyPrint-Systembibliotheken für den PDF-Export automatisch und speichert Einstellungen sowie Verlauf im Volume `adtestpro-data`:

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
docker compose up --build
```

*(Für lokale Entwicklung mit Hot-Reload nutzen Sie `make dev`.)*

### Option 2: Lokales Python (`venv`)

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

*(Lokaler PDF-Export benötigt Pango/Cairo: unter macOS `brew install pango`, unter Debian/Ubuntu `apt-get install libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi8`.)*

### Konfigurieren &amp; erste Evaluation starten

1. Öffnen Sie `http://localhost:8000/settings`, fügen Sie Ihren Provider-Schlüssel hinzu und klicken Sie auf **Test connection** (leere Base URL nutzt **OpenRouter**; Vorlagen für **OpenAI** und lokales **Ollama** enthalten).
2. Öffnen Sie `http://localhost:8000/`, laden Sie ein PNG/JPEG (≤15 MB) hoch, füllen Sie das Brief aus (oder klicken Sie auf **Load sample brief**), wählen Sie bis zu 5 Rubriken und starten Sie den Lauf.
3. Status jederzeit prüfen: `GET /health` und `GET /ready`.

<a id="configuration"></a>
## Konfiguration

| Variable | Erforderlich | Standard | Zweck |
|---|---|---|---|
| Provider-Schlüssel | über UI | — | Verwaltet in **Settings → Provider** (`settings.local.json` `0600` oder OS-Schlüsselbund); wird nicht aus `.env` gelesen |
| Base URL | über UI | OpenRouter | Pro Schlüssel in **Settings → Provider**; leer entspricht `https://openrouter.ai/api/v1` |
| `ADTESTPRO_AUTH_TOKEN` | nein | — | Gemeinsames Token für HTTP Basic (Browser) und `Authorization: Bearer` (API). **Vor Zugriff außerhalb von localhost setzen** |
| `ADTESTPRO_MODEL` | nein | `openai/gpt-4o-mini` | Primäres Modell (Vision-fähig für Extraktion) |
| `ADTESTPRO_MODELS` | nein | — | Kommagetrennter Scoring-Pool, rotiert pro Persona |
| `ADTESTPRO_IMAGE_MODEL` | nein | Primärmodell | Dediziertes Vision-Modell für die Bildextraktion |
| `ADTESTPRO_MAX_CONCURRENCY` | nein | `4` | Maximale parallele Provider-Aufrufe |
| `ADTESTPRO_TIMEOUT_S` | nein | `60` | Timeout pro Aufruf in Sekunden |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | nein | `300` | Gesamtes Zeitbudget pro Lauf in Sekunden |
| `ALLOWED_ORIGINS` | nein | `http://localhost:8000,…` | Erlaubte CORS-Origins |
| `ADTESTPRO_LOG_LEVEL` | nein | `INFO` | Log-Level im Terminal |
| `ADTESTPRO_DATA_DIR` | nein | Repo-Wurzel | Speicherort für `settings.local.json`, `preferences.json` und `adtestpro.db` (Docker: `/data`) |
| `ADTESTPRO_DISABLE_KEYRING` | nein | — | Auf `1` setzen, um OS-Schlüsselbund zu überspringen (Headless/Docker/CI) |
| `ADTESTPRO_REVISION` | nein | — | Code-Revision für Belege in Containern |
| `OPENAI_API_KEY` | nein | — | Nur für Live-Läufe der CLI `benchmarks/evaluate.py` |

<a id="api"></a>
## API

```bash
curl -X POST http://localhost:8000/api/evaluations \
  -F product_description="Wiederverwendbare Isolierflasche" \
  -F campaign_objective="Launch-Creative testen" \
  -F age_min=25 -F age_max=40 \
  -F location="Berlin, Deutschland" \
  -F interests="Laufen, Kaffee" \
  -F pain_points="Zeitmangel, Plastikmüll" \
  -F category_familiarity=casual \
  -F question_ids=attention,clarity,relevance \
  -F persona_count=12 \
  -F image=@ad.png
```

Liefert ein einzelnes `EvaluationResult`-JSON mit Bewertungen, Themen, Empfehlungen und vollständigem Trace. Interaktive OpenAPI-Doku unter `/docs`. Typische Kosten: **~$0.05–0.15** für 12 Personas × 3 Fragen.

<a id="self-hosting"></a>
## Selbst-Hosting &amp; Sicherheit

- **Standardmäßig nur Loopback**: `docker-compose.yml` bindet `127.0.0.1:8000:8000`.
- **Shared-Token-Authentifizierung**: setzen Sie `ADTESTPRO_AUTH_TOKEN`, bevor Sie die App außerhalb von localhost bereitstellen (HTTP Basic im Browser oder `Bearer` in der API; `/health` bleibt offen).
- **CSRF-Schutz &amp; Header**: Same-Origin-Prüfung (`Origin`/`Host` und `Sec-Fetch-Site`), strikte CSP, `X-Frame-Options: DENY`, `nosniff`, `no-referrer` und `Cache-Control: no-store`.
- **Ein Lauf zur Zeit**: Verlauf liegt in `adtestpro.db` unter `ADTESTPRO_DATA_DIR`; Schlüssel und Bilder landen niemals in Logs. Details siehe [SECURITY.md](SECURITY.md).

<a id="benchmarks-rigor"></a>
## Benchmarks &amp; Rigor

- [`benchmarks/README.md`](benchmarks/README.md) — PersonaBench / AdExtract-60 / AdScore-24 Protokolle und menschliche Daten-Gates
- [`benchmarks/evaluate.py`](benchmarks/evaluate.py) — Metriken, bit-identischer Cache-Replay (`replay-cached`), Stabilität (`replay-fresh`) und Spezifitäts-Ablation (`specificity`)
- **240 Offline-Tests** (`python -m pytest tests/ -q`) prüfen Pipeline, API, Sicherheit, Berichte und PDF-Export komplett ohne Netzwerk

<a id="research-grounding"></a>
## Forschungsgrundlage

Personas werden entscheidungsrelevant ausgestaltet (Situation, aktuelle Alternative, Einwände, Beweisbedarf, Wechselkosten) — angelehnt an Park et al. (2024) und Argyle et al. (2022/23) als brief-basierter Differenzierungsmechanismus statt als repräsentative Stichprobe.

<a id="roadmap"></a>
## Roadmap

| Funktion | Status |
|---|---|
| Coverage-Panel, Extraktion, 10 Rubriken, Synthese, Kritiker | **Verfügbar** |
| Statische Creatives: Bildanzeige, Banner, Design-Comp | **Verfügbar** |
| Panelgröße 1–25 &amp; Multi-Model-Debias-Hedge | **Verfügbar** |
| Gespeicherte Läufe, Live-Ansicht &amp; PDF-Export | **Verfügbar** |
| A/B-Creative-Vergleich nebeneinander | Geplant |
| GIF / Kurzvideo (gesampelte Frames) | Geplant |
| Headless-Endpunkt `POST /api/flash` für CI/CD | Geplant |
| Kalibrierung mit menschlichem Panel | **Blockiert durch menschliche Daten** |

<a id="contributing"></a>
## Mitwirken

Issues und Pull Requests sind herzlich willkommen! Siehe [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) und [CHANGELOG.md](CHANGELOG.md). Bitte wahren Sie den ehrlichen Ton und fügen Sie Offline-Tests hinzu.

<a id="license"></a>
## Lizenz

AdTestPro ist **dual lizenziert**:

- **Open Source** — [GNU GPLv3](LICENSE). Kostenlos nutzbar, anpassbar und selbst hostbar, sofern abgeleitete veröffentlichte Werke ebenfalls unter einer GPLv3-kompatiblen Lizenz stehen.
- **Kommerziell** — erforderlich für proprietäre oder geschlossene kommerzielle Nutzung. Siehe [COMMERCIAL_LICENSE.md](COMMERCIAL_LICENSE.md), <https://adtest.pro/license> oder <support@adtestpro.com>.

<p align="center">
  <a href="#quickstart"><strong>Loslegen →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">Beispielbericht lesen</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">Stern auf GitHub geben</a>
</p>

Copyright (c) 2026 Ananya Pathak. Alle Rechte vorbehalten.
