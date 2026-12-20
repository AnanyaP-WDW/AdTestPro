# Quickstart

Get AdTestPro running locally in under three minutes using **Docker Compose**, **plain Docker**, or a **local Python virtual environment**.

## Option 1 — Docker Compose (recommended)

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro

# Build and start on http://127.0.0.1:8000
docker compose up --build

# Or run detached
docker compose up --build -d
docker compose logs -f
```

Settings and run history persist in the `adtestpro-data` Docker volume (`/data`). To stop:

```bash
docker compose down
```

## Option 2 — Plain Docker

```bash
docker build -t adtestpro .
docker run -d --name adtestpro \
  -p 127.0.0.1:8000:8000 \
  -v adtestpro-data:/data \
  -e ADTESTPRO_DATA_DIR=/data \
  --restart unless-stopped \
  adtestpro
```

## Option 3 — Local Python (`venv`)

Requires **Python 3.11+**. For PDF export, WeasyPrint also needs Pango/Cairo system libraries (macOS: `brew install pango`; Debian/Ubuntu: `libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi8 fonts-dejavu-core`).

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## First-run setup (2 minutes)

1. Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.
2. Click the **`Not configured`** badge in the top navbar (or go to **`/settings`**).
3. Add a provider API key (OpenRouter is the default; OpenAI direct and local Ollama endpoints also work) and click **Test connection**.
4. Return to **Flash poll** (`/`) or **A/B test** (`/ab`).

<figure class="atp-shot">
  <img src="../assets/images/settings.png" alt="AdTestPro Settings page with named API keys, OS keychain toggle, and model selector">
  <figcaption>Settings UI — keys are stored locally in <code>settings.local.json</code> (mode <code>0600</code>) or your OS keychain, never logged.</figcaption>
</figure>

## Run your first experiment in one click

=== "Flash Poll (1 creative)"
    1. Open **Flash poll** (`/`).
    2. Click **Load sample brief** — fills the Northbrew cold-brew brief **and** automatically attaches the bundled `sample-ad.jpg` creative.
    3. Click **Run flash poll**.

    <figure class="atp-shot">
      <img src="../assets/images/flash-poll-brief.png" alt="Flash Poll form with creative upload, campaign objective, and Load sample brief button">
      <figcaption>Flash Poll form — click <strong>Load sample brief</strong> to fill the brief and attach the sample creative automatically.</figcaption>
    </figure>

=== "Synthetic A/B Test (2 creatives)"
    1. Open **A/B test** (`/ab`).
    2. Click **Load sample A/B test** — fills the shared brief **and** attaches both bundled Northbrew creatives (`sample-ad.jpg` vs. `sample-ad-b.jpg` with social proof + taste guarantee).
    3. Keep **Dual-pass position swap** checked (recommended) and click **Run A/B test**.

    <figure class="atp-shot">
      <img src="../assets/images/ab-form.png" alt="Synthetic A/B test form with side-by-side Variant A and Variant B upload cards">
      <figcaption>Synthetic A/B form — side-by-side control and challenger creatives evaluated by the same coverage panel.</figcaption>
    </figure>

## Typical runtime & cost

| Experiment | Panel | Rubrics | Approx. calls | Typical cost (`openai/gpt-4o-mini`) |
|---|---|---|---|---|
| **Flash Poll** | 12 personas | 3–4 | ~16–18 | **~$0.05–$0.15** |
| **A/B Test (dual-pass swap)** | 12 personas | 4 | ~54 | **~$0.15–$0.30** |
| **A/B Test (counterbalanced single-pass)** | 12 personas | 4 | ~42 | **~$0.10–$0.22** |

Actual costs depend on your selected model pool (`ADTESTPRO_MODELS`), vision model (`ADTESTPRO_IMAGE_MODEL`), and creative complexity. Cost estimates inside run receipts use a documented blended reference rate (`$0.001 / 1k tokens`) — not a live billing feed.
