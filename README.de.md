<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — synthetische Fokusgruppen für Ad-Creatives" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>Synthetische Fokusgruppen für Ad-Creatives — ein schnelles, ehrliches Screening-Signal,
  bevor Sie menschliche Forschung beauftragen.</strong>
</p>

<p align="center">
  Testen Sie Anzeigen, Banner und Creatives gegen ein Coverage-Panel aus KI-Personas, erhalten
  Sie evidenzverknüpfte Bewertungen auf stabilen Rubriken und lesen Sie einen entscheidungsreifen
  Bericht. Selbst gehostet, mit Ihren eigenen Provider-Schlüsseln.
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-blue" alt="Lizenz: GPLv3 oder kommerziell"></a>
  <img src="https://img.shields.io/badge/python-3.11-blue" alt="Python 3.11">
  <img src="https://img.shields.io/badge/tests-229%20offline-brightgreen" alt="229 Offline-Tests">
  <img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="Mit FastAPI gebaut">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es-ES.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="#see-it-in-action"><strong>Im Einsatz sehen</strong></a> ·
  <a href="#quickstart"><strong>Schnellstart</strong></a> ·
  <a href="#license"><strong>Lizenz</strong></a>
</p>

> **Ehrlicher Hinweis.** AdTestPro erzeugt schema-gültige, evidenzverknüpfte Anzeigenbewertungen.
> Es ist ein experimentelles Signal zur Creative-Auswahl — kein Ersatz für menschliche
> Forschung — und erhebt keine Aussagen zu CTR, Umsatz oder kausalem Lift.

[Im Einsatz sehen](#see-it-in-action) · [Problem](#problem) · [Das erhalten Sie](#what-you-get) · [So funktioniert es](#how-it-works) · [Schnellstart](#quickstart) · [Konfiguration](#configuration) · [API](#api) · [Selbst-Hosting &amp; Sicherheit](#self-hosting) · [Benchmarks &amp; Rigor](#benchmarks-rigor) · [Forschung](#research-grounding) · [Roadmap](#roadmap) · [OpenCode-Team](#team) · [Lizenz](#license)

<a id="see-it-in-action"></a>
## Im Einsatz sehen

Sie möchten die vollständige Ausgabe sehen, bevor Sie etwas ausführen? Öffnen Sie einen echten Bericht:
**[Instantly — automatisierte Ansprache (PDF, Panel mit 25 Personas)](examples/instantly-automated-outreach.pdf)** oder
**[KI-Renovierungsschätzungen (PDF, Panel mit 25 Personas)](examples/ai-remodelling-estimates.pdf)** —
Ausführungskontext, visuelle Übersichtsdiagramme, Dimensionsbewertungen, Zielgruppen-Themen,
strukturierte Extraktion, Coverage-Panel und Methodik.

| Geführter Brief | Zielgruppendefinition |
|---|---|
| **Schritt 1** — Creative mit sofortiger lokaler Vorschau hochladen; es wird einmal analysiert und nie zwischen Ausführungen gespeichert. | **Schritt 2** — Personas entstehen nur aus dem, was Sie liefern: Alter, Standort, Interessen, Pain Points, Vertrautheit plus optionales Targeting. |
| ![Geführter Evaluations-Brief mit lokaler Bildvorschau](assets/screenshot-brief.png) | ![Formular zur Zielgruppendefinition](assets/screenshot-audience.png) |

| Recherche-Setup | Ehrlicher Wartezustand |
|---|---|
| **Schritt 3** — bis zu 5 Fragen aus einer Bank mit zehn Fragen auswählen und die Panelgröße festlegen (1–25 Personas); die Ausführungszusammenfassung hält Ihre Auswahl fest. | Keine falschen Fortschrittsbalken: eine Statuszeile und ein Laufzeit-Timer, während Personas unabhängig antworten. |
| ![Recherche-Setup mit Fragenkarten und Panelgröße](assets/screenshot-research-setup.png) | ![Ehrlicher Wartezustand während die Evaluation läuft](assets/screenshot-pending.png) |

<a id="problem"></a>
## Das Problem, das AdTestPro löst

Menschliche Forschung ist der Goldstandard, dauert aber Wochen und kostet Tausende.
Bauchgefühl-Reviews sind sofort verfügbar, aber unkalibriert. AdTestPro liegt dazwischen:
**Feedback-Schleifen mit Flash-Poll-Geschwindigkeit**, mit denen Sie ein Creative-Konzept testen,
strukturierte Bewertungen von 1–25 KI-Personas erhalten, iterieren und wiederholen können — bevor
Sie sich auf teure menschliche Validierung festlegen. Führen Sie denselben Brief gegen
verschiedene Creatives aus, um Signale zu vergleichen, oder ändern Sie jeweils eine Variable,
um zu isolieren, was den Ausschlag gibt.

Nutzen Sie es, um mehrere Richtungen schnell zu screenen und die stärksten Kandidaten
einem menschlichen Panel vorzulegen — nicht, um dieses Panel zu ersetzen.

<a id="what-you-get"></a>
## Das erhalten Sie

| Fähigkeit | Das erhalten Sie |
|---|---|
| **Flash-Poll-Workflow** | Hochladen → Zielgruppe definieren → bewerten → iterieren. Ein vollständiger Zyklus dauert 1–3 Minuten. Ändern Sie jeweils eine Variable, um zu isolieren, was den Ausschlag gibt, oder führen Sie denselben Brief gegen verschiedene Creatives aus, um Signale zu vergleichen. Ein strukturierter A/B-Vergleich ist auf der [Roadmap](#roadmap) geplant. |
| **Coverage-Panel, keine fiktiven Menschen** | Bis zu 25 Personas (Standard 12), die Ihre Pain Points, Interessen, Vertrautheit, Preisempfindlichkeit und Haltung von skeptisch→empfänglich abdecken — plus **entscheidungsrelevante Spezifität**: Jede Persona erhält eine konkrete Situation, ein Job-to-be-Done, eine aktuelle Alternative, Einwände, Beweisbedarf und Wechselkosten. Jede Tatsache ist auf Ihren Brief (`supplied`) oder auf eine Inferenz (`hypothesis + basis`) zurückführbar. Keine Namen, keine Hintergrundgeschichten, keine sensiblen Attribute. |
| **Trennung von Beobachtung und Interpretation** | Sichtbarer Text (exakt), Marke, Claims, CTA mit Evidenzzitaten und Bildregionen — getrennt von Lesarten zu Ton, Symbolik und Persuasion. Fehlende Logos, Preise oder CTAs bleiben `unknown` und werden nie erfunden. |
| **Stabile 1–5-Rubriken** | Ein Katalog aus zehn Rubriken — Aufmerksamkeit, Klarheit, Relevanz, Glaubwürdigkeit, Handlungsabsicht, Markensalienz, Unterscheidbarkeit, emotionale Reaktion, Erinnerungswert, Informationssuffizienz — jeweils mit Verhaltensankern; wählen Sie bis zu fünf pro Ausführung. Uneinigkeit erweitert die Spanne, statt sie wegzumitteln; Minderheitsmeinungen überstehen die Synthese konstruktionsbedingt. |
| **Modell-Hedge** | Ein optionaler `ADTESTPRO_MODELS`-Pool rotiert während der Bewertung Modelle über die Personas, sodass die Vorannahmen eines Anbieters nicht jedes Urteil dominieren können. Die Bildextraktion nutzt ein dediziertes Vision-Modell. Die pro Aufruf verwendeten Modelle werden in den Nachweisen festgehalten. |
| **Nachweise** | Jede Ausführung erfasst Modell-IDs, Prompt-Hashes, Token-Verbrauch, Latenz, Reparaturen, Warnungen und die Code-Revision. Das Replay aus dem Cache ist bitgenau deterministisch. |
| **Selbst gehostete Provider-Schlüssel & Modelle** | Im Tab **Settings** benannte Provider-Schlüssel hinzufügen / bearbeiten / aktivieren / aufdecken / löschen (jeweils mit eigener Base URL) und aus den getesteten Kontrollkästchen das primäre Modell, den Bewertungspool und das Bildmodell wählen. Secrets bleiben in der gitignorierten `settings.local.json` (Modus 0600) oder im Schlüsselbund des Betriebssystems; Schlüssel werden nie aus `.env` gelesen. |
| **Visueller Bericht + PDF-Export** | Rangierte Dimensionsmittelwerte (±1 sd), Bewertungsverteilungen, eine Persona×Dimension-Heatmap, ein Profil-Radar, Panel-Zusammensetzung, Themen-Sentiment, Modellmix und Evidenzkonfidenz — alles reines HTML/CSS, sodass das **PDF** per Klick dieselben Daten wie die Seite trägt. |
| **Professionelle Operator-UI** | Geführtes dreistufiges Formular, lokale Bildvorschau, Validierung auf Feldebene, ehrlicher Wartezustand, entscheidungsreifer Bericht mit Verteilungen und Evidenzankern. Hell/Dunkel, per Tastatur zugänglich, keine CDN-Abhängigkeiten. |

<a id="how-it-works"></a>
## So funktioniert es — Flash Poll (Panel mit festen Fragen)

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

Blaue Stufen sind begrenzte LLM-Aufrufe (je eine Reparaturrunde, vollständig nachverfolgt); grüne Stufen
sind reines Python; violette Stufen sind das Settings-/Provider-Gate. Die Ausführung startet erst,
wenn ein gespeicherter Schlüssel aktiv ist (`/ready`); die Aggregationsstufe friert die Bewertungen vor
der Synthese und dem Critic-Lauf ein — das Modell kann Zahlen kontextualisieren, sie aber nie bewegen.
Die Konsistenzprüfung ist nur beratend (warnt, blockiert nie); das Antwort-Fan-out startet N parallele
Aufrufe (4 gleichzeitig), jeder mit seinem Pool-Modell markiert. Jede abgeschlossene Ausführung wird
anschließend zur Historie in lokalem SQLite erfasst.

**Resilienz.** Jede LLM-Stufe ist auf drei Provider-Aufrufe begrenzt: Wenn das Modell
`json_schema`/`json_object` ablehnt, verwirft der Adapter das Antwortformat und reserviert trotzdem eine
Schema-Reparatur, die den Validierungsfehler mitträgt. Leicht fehlerhafte Extraktionsausgaben werden
gerettet (ein Wert ohne Evidenz wird mit sichtbarer Warnung auf `unknown` herabgestuft), statt die
gesamte Ausführung scheitern zu lassen, und ein fehlgeschlagenes Bildmodell wird einmal mit dem
primären Modell wiederholt. Die Persona-Generierung wird nur bei harten Constraint-Fehlern neu
angestoßen — eine fehlende Spezifitätsgrundlage ist eine Warnung, und Coverage-Felder werden aus den
Slots gestempelt. Der Schlüsselbund-Zugriff ist begrenzt, damit ein gesperrter Schlüsselbund oder ein
Headless-Betrieb den Start nie blockiert — setzen Sie `ADTESTPRO_DISABLE_KEYRING=1`, um ihn vollständig
zu überspringen.

<a id="quickstart"></a>
## Schnellstart

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Öffnen Sie `http://localhost:8000/settings`, fügen Sie Ihren Provider-Schlüssel hinzu und aktivieren Sie ihn. Eine leere
Base URL wird zu **OpenRouter** (`https://openrouter.ai/api/v1`) aufgelöst; verwenden Sie
`https://api.openai.com/v1` für einen direkten OpenAI-Schlüssel. Schlüssel werden in der gitignorierten
`settings.local.json` (Modus 0600) gespeichert; `.env`-Schlüssel werden nicht gelesen.

Auch die Modelle werden hier gewählt, im Abschnitt **Models** des Tabs **Settings**: das primäre
Textmodell, ein optionaler Bewertungspool (die getesteten Kontrollkästchen), das Bildmodell und
das Zeitlimit pro Aufruf — keine Env-Dateien erforderlich.

Öffnen Sie dann `http://localhost:8000/`, füllen Sie den Brief aus, laden Sie ein PNG/JPEG hoch (≤15MB), wählen Sie bis zu
5 Fragen aus der Bank mit zehn Rubriken, legen Sie die Panelgröße fest und starten Sie. `GET /ready` meldet `{"ready": true}`, wenn
die App konfiguriert ist; `GET /health` ist die Offline-Liveness-Probe.

Jede gespeicherte Ausführung kann von der Berichtsseite oder aus der **Runs**-Liste als **PDF** heruntergeladen werden —
dieselben Abschnitte, Zahlen und Diagramme wie die Seite, für den Druck aufbereitet. Der PDF-Export nutzt
WeasyPrint; er benötigt die pango/cairo-Systembibliotheken (das Docker-Image installiert sie, unter
macOS `brew install pango`). Fehlen sie, wird der Button ausgeblendet und die Route
gibt 503 zurück, sodass die App trotzdem läuft.

Docker ist der empfohlene Weg zum Selbst-Hosting: siehe [Selbst-Hosting &amp; Sicherheit](#self-hosting).

<a id="configuration"></a>
## Konfiguration

| Variable | Erforderlich | Standard | Zweck |
|---|---|---|---|
| Provider-Schlüssel | über UI | — | In **Settings → Provider** hinzufügen/aktivieren; gespeichert in `settings.local.json`, nicht aus `.env` gelesen |
| Base URL | über UI | OpenRouter | Pro Schlüssel in **Settings → Provider**; leer wird zu `https://openrouter.ai/api/v1` aufgelöst. Die Umgebungsvariable `ADTESTPRO_BASE_URL` gilt nur für die Benchmark-CLI |
| `OPENAI_API_KEY` | nein | — | Wird nur von Live-Ausführungen in `benchmarks/evaluate.py` und anderen direkten `llm.shared_client`-Konsumenten verwendet |
| `ADTESTPRO_MODEL` | nein | `openai/gpt-4o-mini` | Primäre Modell-ID (visionsfähig für die Extraktion). Wird in **Settings → Models** oder per Env gesetzt; OpenRouter nutzt `vendor/model`-IDs |
| `ADTESTPRO_MODELS` | nein | — | Kommagetrennter Pool, der während der Bewertung über die Personas rotiert (der Debias-Hedge). Die getesteten Kontrollkästchen in **Settings → Models** wählen oder per Env setzen |
| `ADTESTPRO_IMAGE_MODEL` | nein | primäres Modell | Dediziertes Vision-Modell für den einzelnen Bild-Extraktionsaufruf; muss Bildeingaben akzeptieren. Wird in **Settings → Models** oder per Env gesetzt |
| `ADTESTPRO_MAX_CONCURRENCY` | nein | `4` | Maximale Anzahl gleichzeitiger Provider-Aufrufe |
| `ADTESTPRO_TIMEOUT_S` | nein | `60` | Zeitlimit pro Aufruf (120+ für strukturierte Generierungen mit ~6k Tokens setzen) |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | nein | `300` | Wall-Clock-Budget für die gesamte Ausführung |
| `ALLOWED_ORIGINS` | nein | `http://localhost:8000,…` | CORS-Allowlist |
| `ADTESTPRO_LOG_LEVEL` | nein | `INFO` | Terminal-Log-Level |
| `ADTESTPRO_DATA_DIR` | nein | Repo-Wurzel | Ablageort von `settings.local.json`, `preferences.json` und `adtestpro.db`. Docker setzt `/data`, ein benanntes Volume, damit Einstellungen und Historie Rebuilds überstehen |
| `ADTESTPRO_DISABLE_KEYRING` | nein | — | Auf `1` setzen, um den OS-Schlüsselbund vollständig zu überspringen (headless/CI/gesperrte Schlüsselbunde); Secrets bleiben in der 0600-Settings-Datei |
| `ADTESTPRO_REVISION` | nein | — | Code-Revision, die in den Nachweisen gestempelt wird, wenn git nicht verfügbar ist (Container) |

**Modellkonfiguration** — im Abschnitt **Models** des Tabs **Settings** oder per Env festlegen (UI-Werte
überschreiben Env):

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

Gibt ein einzelnes `EvaluationResult` zurück: `status`, `brief`, `personas`, `extraction`,
`responses`, `scores.per_question` (Mittelwert, Median, Standardabweichung, Verteilung, Uneinigkeit),
`themes`, `recommendations`, `uncertainty` und eine vollständige `trace` der Provider-Aufrufe.
Der optionale `Idempotency-Key`-Header ermöglicht sicheres Replay. Vollständige Verträge: `/openapi.json`,
interaktive Dokumentation unter `/docs`.

Kosten: ~$0.05–0.15 für eine Ausführung mit 12 Personas × 3 Fragen; der Betrag skaliert mit Panelgröße und
Fragenanzahl.

<a id="self-hosting"></a>
## Selbst-Hosting &amp; Sicherheit

### Docker

**Mit Docker Compose (empfohlen):**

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

**Mit einfachem Docker (ohne Compose):**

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

Docker speichert Einstellungen, gemerkte Eingaben und Ausführungsverlauf im benannten
Volume `adtestpro-data` (eingehängt unter `/data`), sodass Rebuilds Ihre Konfiguration nicht zurücksetzen.
Das Evaluationsformular merkt sich Ihren Brief, die Panelgröße und die Fragenauswahl zwischen Ausführungen
(das hochgeladene Bild wird nie gespeichert); verwenden Sie **Clear saved inputs**, um sie zu vergessen.

### Einstellungen & Ausführungsverlauf

- **Settings** (Navigationsleiste) — Abschnitte **Provider** und **Models**: benannte
  Provider-Schlüssel verwalten (**hinzufügen / bearbeiten / aktivieren / aufdecken / löschen**), jeweils mit eigener
  Base URL; auf derselben Seite das primäre Textmodell, einen optionalen Bewertungspool
  (nur getestete Modelle), das Bildmodell und das Zeitlimit pro Aufruf wählen — plus ein
  Verbindungstest mit einem Klick auf dem aktiven Schlüssel. Secrets werden standardmäßig
  in der gitignorierten `settings.local.json` (Modus 0600) gespeichert, oder im **OS-Schlüsselbund**
  (Keychain / Credential Manager / Secret Service), wenn dieser Schalter aktiviert ist und das
  Paket `keyring` installiert ist. Provider-Schlüssel werden nie aus `.env` gelesen; dieser Env-Pfad
  bleibt für die Benchmark-CLI.
- **Runs** (Navigationsleiste): jede abgeschlossene Evaluation — Browser oder API, Erfolg oder
  Fehler — wird in lokalem SQLite (`data/adtestpro.db`, nur Standardbibliothek) mit
  ihrem vollständigen Bericht und Thumbnail erfasst. Schlüssel werden nie gespeichert.
- **Eine Evaluation zur Zeit.** Während eine Ausführung aktiv ist, wird jeder Besuch von `/` auf
  `/runs/{id}/live` umgeleitet — Stufe, beantwortete Personas und ein Fortschrittsbalken.
  Das Verlassen oder Schließen des Tabs verliert die Ausführung nicht; sie läuft serverseitig weiter und
  wird bei Abschluss erfasst. Eine zweite Einreichung wird umgeleitet (Browser) oder mit `409` (API)
  abgelehnt. API-Ausführungen belegen denselben Slot, sodass UI und API nie gemeinsam laufen.
- Einzelnutzer-Annahme: AdTestPro ist selbst gehostet und auf einen einzigen Nutzer ausgelegt, ohne
  Authentifizierungsschicht; Einstellungen und Historie sind serverglobal, sodass gleichzeitige
  Nutzer sie teilen würden — Multiuser-Isolation erfordert Auth und liegt außerhalb des Umfangs.

### Sicherheitshinweise

Niemals `.env` oder `settings.local.json` committen. Provider-Schlüssel werden von der Settings-
UI verwaltet: gespeichert in `settings.local.json` (Modus 0600) oder, wenn aktiviert, im OS-Schlüsselbund — nicht
aus der Umgebung gelesen. Die App protokolliert niemals Schlüssel, Prompts, Bilder oder Persona-Profile
— Ausführungsprotokolle enthalten ausschließlich IDs, Stufen-Timings und Token-Zahlen.

### Beschaffung & Lizenzierung

AdTestPro ist **doppellizenziert**: Open Source unter **GPLv3** oder eine **kommerzielle
Lizenz** (pro Entwickler / Team / Organisation) für proprietäre Nutzung. Die genauen Bedingungen und
Kontaktdaten finden Sie unter [Lizenz](#license).

<a id="benchmarks-rigor"></a>
## Benchmarks &amp; Rigor

- `benchmarks/README.md` — PersonaBench- / AdExtract-60- / AdScore-24-Protokolle, Gate-
  Schwellen und was an menschlichen Daten blockiert ist
- `benchmarks/evaluate.py` — Metriken + deterministisches Replay (`replay-cached`, `replay-fresh`)
  + die generisch-vs-spezifisch-Persona-Ablation (`specificity --brief … --image …`)
- 229 Offline-Tests (`pytest tests/`) führen die vollständige Pipeline auf Fixtures ohne Netzwerk aus

<a id="research-grounding"></a>
## Forschungsgrundlage

**Persona-Spezifität.** Personas werden *entscheidungsrelevant* gestaltet — konkrete Situation,
Einwände, Beweisbedarf, Wechselkosten — statt dekorativ. Das folgt der Evidenz: Agenten, die auf
reichen Selbstauskünften fußen, erreichen 82–86% der Test–Retest-Konsistenz der Teilnehmenden selbst
gegenüber **74% bei reinen demografischen Angaben**, doch die Zugewinne **flachen ab**, sobald
ausreichend domänenspezifische Evidenz vorliegt (Park et al., 2024); und die Konditionierung auf
detaillierte, *echte* soziodemografische Hintergrundgeschichten reproduziert die Antwortverteilungen
menschlicher Untergruppen, während nicht fundiertes Detail Stereotype zu verstärken droht (Argyle et al.,
2022/23). Spezifität ist also ein **im Brief verankerter Differenzierungsmechanismus**, keine
Behauptung von Repräsentativität — das Panel bleibt ein Coverage-Panel, und die generisch-vs-spezifisch-
Ablation (`benchmarks/evaluate.py specificity`) misst, ob sie die Antwortstreuung und Attributnutzung
tatsächlich erhöht. Spezifitätsprüfungen sind **beratende Warnungen** (sie lehnen eine Ausführung nie ab),
und Pain-/Interesse-Coverage wird **serverseitig aus den Coverage-Slots gestempelt**, sodass Paraphrasen
oder Tippfehler im Brief ein ansonsten gutes Panel nicht ungültig machen können.

<details>
<summary><strong>Akademisch (meistzitiert zuerst)</strong></summary>

1. Generative Agents (Park et al., Stanford/Google, UIST'23) — 25-agent society — <https://arxiv.org/abs/2304.03442>
2. Out of One, Many / Silicon Samples (Argyle et al., 2022/23) — template for persona conditioning — <https://arxiv.org/abs/2209.06899>
3. Automatic Understanding of Image/Video Ads (Hussain et al., CVPR'17) — Pitt Ads 64k benchmark — <https://people.cs.pitt.edu/~kovashka/ads/>
4. Generative Agent Simulations of 1,000 People (Stanford, 2024) — <https://arxiv.org/abs/2411.10109>
5. Persuasion Strategies in Ads (AAAI'23) — <https://doi.org/10.1609/aaai.v37i1.25076>
6. Focus Agent: LLM Virtual Focus Group (2024) — <https://arxiv.org/html/2409.01907>
7. ADVI-SOR (ACL Industry'26) — <https://aclanthology.org/2026.acl-industry.28.pdf>
8. TRADE (ACL'24) — <https://aclanthology.org/2024.acl-short.77.pdf>

</details>

<details>
<summary><strong>Industrie / populär</strong></summary>

9. Microsoft TinyTroupe — <https://github.com/microsoft/TinyTroupe>
10. I Asked 100 AI Agents to Judge an Ad (Every.to, 2025) — <https://every.to/also-true-for-humans/how-i-made-ai-think-like-a-focus-group>
11. Evidenza / Toluna Instant / SyntheticUsers + FishDog — <https://www.evidenza.ai/>
12. your-ai-focus-group (OSS near-clone) — <https://github.com/shagghiesuperstar/your-ai-focus-group>

</details>

<a id="roadmap"></a>
## Roadmap

| Fähigkeit | Status |
|---|---|
| Coverage-Panel, Extraktion, Rubrik-Bewertung, Synthese, Critic | **Umgesetzt** |
| Statische Creative-Arten: Image-Ad, Display-Banner (Slot-Maßstab), Design-Comp | **Umgesetzt** |
| GIF / Kurzvideo (gesampelte Frames, nur visuell) | Geplant |
| Benutzerdefinierte Panelgröße (1–25) | **Umgesetzt** |
| Multimodell-Debias-Hedge | **Umgesetzt** |
| Gespeicherte Ausführungen / Historie / teilbare Berichts-URLs | **Umgesetzt** |
| Side-by-side-A/B-Creative-Vergleich | Geplant — denselben Brief gegen zwei Creatives ausführen, Bewertungen, Verteilungen und Evidenz in einer einzigen Ansicht vergleichen |
| Flash-Poll-API-Endpunkt | Geplant — `POST /api/flash` liefert Bewertungen ohne UI, zur Integration in CI/CD- oder Ad-Builder-Pipelines |
| Kalibrierung mit menschlichen Panels für Benchmark-Gates | **Blockiert durch menschliche Daten** |

<a id="team"></a>
## OpenCode-Entwicklungsteam

Dieses Repository enthält ein projektlokales OpenCode-Team für begrenzte Entwicklungsarbeit:

```text
/team Audit the v2 branch and propose the next implementation task
/team Add a regression test for the active-run 409 response
```

Die Teamleitung koordiniert einen schreibgeschützten Planer, in isolierten Worktrees arbeitende
Entwickler, einen schreibgeschützten Reviewer und einen Integrator. Kandidatenänderungen liegen unter dem ignorierten
Verzeichnis `.adtestpro-team/worktrees/`; der Haupt-Worktree bleibt sauber, bis Sie
einen Merge genehmigen. Verträge und Evidenz werden unter `.adtestpro-team/runs/` gespeichert.
Committen Sie das Setup vor dem ersten Lauf; die Leitung weigert sich, von einem schmutzigen
Worktree zu starten.

Das Standard-Gate ist die Offline-CI-Suite plus Byte-Kompilierung. Live-Provider-
Aufrufe, frische Benchmarks und Human-Data-Gates bleiben manuell. Team-Agenten können nicht
mergen, pushen, taggen oder veröffentlichen; Secret-Pfade sind gesperrt und Shell-Zugriff ist
strikt per Allowlist begrenzt.

## Mitwirken

Issues und PRs sind willkommen. Behalten Sie den ehrlichen Ton des Projekts bei: keine überhöhten
Aussagen, und jedes neue Bewertungsverhalten wird mit Offline-Tests ausgeliefert.

<a id="license"></a>
## Lizenz

AdTestPro ist **doppellizenziert**:

- **Open Source** — [GNU GPLv3](LICENSE). Kostenlose Nutzung, Änderung und Selbst-Hosting, wenn Ihr
  Projekt ebenfalls unter einer GPLv3-kompatiblen Lizenz veröffentlicht wird.
- **Kommerziell** — erforderlich für proprietäre Produkte, kommerzielle Websites, Projekte und
  Anwendungen, bei denen Sie Ihren Quellcode privat halten, einschließlich Produkten, die Sie verkaufen.
  Tarife pro Entwickler, Team und Organisation sind unter
  <https://adtestpro.com/license> oder per support@adtestpro.com verfügbar.

<a id="cta"></a>
## In Minuten mit dem Screening beginnen, nicht in Wochen

Klonen Sie das Repository, führen Sie den Schnellstart aus, fügen Sie einen Provider-Schlüssel in **Settings** hinzu und testen Sie Ihr
nächstes Creative gegen eine synthetische Zielgruppe. Es ist Open Source und selbst gehostet, sodass Sie
den gesamten Workflow ausprobieren können, bevor Sie sich einem menschlichen Panel — oder einer kommerziellen
Lizenz — verpflichten.

<p align="center">
  <a href="#quickstart"><strong>Loslegen →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">Beispielbericht lesen</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">Mit einem Stern unterstützen</a>
</p>

Copyright (c) 2026 Ananya Pathak. Alle Rechte vorbehalten.
