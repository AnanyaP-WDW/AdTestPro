<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — pruebas sintéticas para creatividades publicitarias" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>Pruebas sintéticas para creatividades publicitarias — una señal de filtrado
  rápida y honesta antes de encargar investigación con humanos.</strong>
</p>

<p align="center">
  Evalúa anuncios, banners y diseños frente a un panel de cobertura de 1–25 personas de IA,
  obtén puntuaciones deterministas vinculadas a evidencia en rúbricas estables y exporta un
  informe PDF listo para imprimir. Autoalojado, con tus propias claves de proveedor.
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-1e4bc8" alt="Licencia: GPLv3 o comercial"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"></a>
  <a href="#self-hosting"><img src="https://img.shields.io/badge/docker-ready-2496ed" alt="Listo para Docker"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="Creado con FastAPI"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers"><img src="https://img.shields.io/github/stars/AnanyaP-WDW/AdTestPro?style=flat&color=1e4bc8" alt="Estrellas en GitHub"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es-ES.md"><strong>Español</strong></a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://adtest.pro/"><strong>Sitio web</strong></a> ·
  <a href="https://docs.adtest.pro/"><strong>Documentación</strong></a> ·
  <a href="#see-it-in-action"><strong>Ver en acción</strong></a> ·
  <a href="#quickstart"><strong>Inicio rápido</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf"><strong>Informe de ejemplo (PDF)</strong></a> ·
  <a href="#license"><strong>Licencia</strong></a>
</p>

> **Etiqueta honesta.** AdTestPro genera evaluaciones publicitarias válidas por esquema y
> vinculadas a evidencia. Es una señal experimental de cribado creativo — no un sustituto
> de la investigación humana — y no hace afirmaciones de CTR, ventas ni incremento causal.

[Ver en acción](#see-it-in-action) · [¿Por qué AdTestPro?](#why-adtestpro) · [Qué obtienes](#what-you-get) · [Cómo funciona](#how-it-works) · [Inicio rápido](#quickstart) · [Configuración](#configuration) · [API](#api) · [Autoalojamiento y seguridad](#self-hosting) · [Benchmarks y rigor](#benchmarks-rigor) · [Investigación](#research-grounding) · [Hoja de ruta](#roadmap) · [Contribuir](#contributing) · [Licencia](#license)

<a id="see-it-in-action"></a>
## Ver en acción

Cada ejecución produce un informe listo para tomar decisiones: medias por dimensión (±1 DE),
distribuciones de puntuación, mapa de calor persona×dimensión, radar de perfil, temas de
audiencia, recomendaciones concretas, extracción de observación/interpretación y exportación
en **PDF** con un clic.

![Informe de evaluación de AdTestPro con KPIs, puntuaciones por dimensión y acciones recomendadas](assets/screenshot-report.png)

¿Quieres ver resultados reales de 25 personas antes de instalar nada? Abre un PDF completo:
- **[Instantly — prospección automatizada (PDF, panel de 25 personas)](examples/instantly-automated-outreach.pdf)**
- **[Presupuestos de reforma con IA (PDF, panel de 25 personas)](examples/ai-remodelling-estimates.pdf)**

### Flujo de cribado en tres pasos

| 1. Brief guiado y vista previa | 2. Configuración de 10 rúbricas | 3. Progreso en vivo (seguro al cerrar) |
|---|---|---|
| Sube un anuncio, banner o diseño con vista previa local instantánea, o pulsa **Load sample brief** para probar un brief de ejemplo en segundos. | Elige hasta 5 dimensiones de un banco de diez rúbricas 1–5 ancladas y define un panel de 1 a 25 personas. | Sigue las etapas y respuestas en tiempo real mientras se ejecuta en el servidor: cerrar o recargar la pestaña nunca pierde el análisis. |
| ![Brief guiado con vista previa local de imagen](assets/screenshot-brief.png) | ![Configuración de investigación con banco de 10 rúbricas y tamaño del panel](assets/screenshot-research-setup.png) | ![Vista de progreso de evaluación en vivo](assets/screenshot-live.png) |

<a id="why-adtestpro"></a>
## ¿Por qué AdTestPro en lugar de pegar el anuncio en ChatGPT?

La investigación humana es el estándar de oro, pero lleva semanas y cuesta miles. Pegar un
anuncio en un chat es instantáneo, pero devuelve respuestas complacientes y sin calibrar que
cambian cada vez. AdTestPro se sitúa en medio:

| Fallo en prompts ad-hoc con LLMs | Cómo lo resuelve AdTestPro |
|---|---|
| **El modelo inventa o suaviza números** | Cada persona responde de forma independiente en rúbricas 1–5; **Python puro calcula y congela** medias, medianas, DE, distribuciones y desacuerdos antes de la síntesis. |
| **Dominan los sesgos de un solo proveedor** | La **cobertura multimodelo** opcional (`ADTESTPRO_MODELS`) rota personas entre proveedores (OpenAI, Anthropic, DeepSeek, Zhipu) y registra el modelo por llamada. |
| **Alucinación de ofertas, logos o precios** | Separación estricta **observación vs. interpretación**: el texto visible, marca y CTA exigen citas con región de imagen; lo ausente queda como `unknown`. |
| **Promediar oculta objeciones fuertes** | El desacuerdo amplía el rango y activa avisos explícitos; **las opiniones minoritarias sobreviven a la síntesis por construcción**. |
| **Sin trazabilidad ni reproducibilidad** | Cada ejecución guarda modelos, hashes de prompts, tokens, latencia y revisión de código en SQLite local (`adtestpro.db`) con exportación PDF en un clic. |

Úsalo para filtrar direcciones rápidamente y llevar los mejores candidatos a un panel humano — no para sustituirlo.

<a id="what-you-get"></a>
## Qué obtienes

| Capacidad | Detalles |
|---|---|
| **Flujo flash-poll** | Sube → define audiencia → puntúa → itera en 1–3 minutos. Soporta **anuncios de imagen**, **banners** (a escala de espacio) y **diseños estáticos**. |
| **Panel de cobertura, no personas inventadas** | 1–25 personas (12 por defecto) que cubren tus puntos de dolor, intereses, familiaridad, sensibilidad al precio y postura (escéptica→receptiva), con situación concreta, objeciones, pruebas necesarias y coste de cambio. Sin nombres falsos ni atributos sensibles. |
| **Rúbricas estables 1–5** | Diez rúbricas ancladas: *atención, claridad, relevancia, credibilidad, intención de acción, notoriedad de marca, diferenciación, respuesta emocional, memorabilidad y suficiencia informativa* (hasta 5 por ejecución). |
| **Cobertura multimodelo** | Rota modelos entre personas durante la puntuación (`ADTESTPRO_MODELS`) más un modelo de visión dedicado (`ADTESTPRO_IMAGE_MODEL`) para la extracción de imagen. |
| **Claves y proveedores autoalojados** | Gestiona varias claves con nombre en **Settings** (OpenRouter por defecto, OpenAI directo o endpoints locales compatibles como Ollama). Guardadas en `settings.local.json` (`0600`) o el llavero del sistema. |
| **Informe visual + PDF** | Medias ordenadas (±1 DE), distribuciones, mapa de calor, radar, composición del panel, sentimiento y confianza de evidencia — todo en HTML/CSS puro para que el PDF coincida exactamente con la web. |
| **Interfaz sin CDN** | Tema claro/oscuro, accesible por teclado, vista previa local, entradas recordadas, botón **Load sample brief** y cero dependencias externas. |

<a id="how-it-works"></a>
## Cómo funciona — Pipeline Flash Poll

```mermaid
flowchart TD
    A0{"Settings · ¿proveedor listo?<br/>(clave activa + Base URL)"}
    A0 -->|"no"| S0["Página Settings<br/>(añadir / editar / activar clave)"]
    S0 --> A0
    A0 -->|"sí"| A["Brief + creatividad<br/>(formulario / API)"]
    A --> B{"P1 · validar<br/>(Python puro)"}
    B -->|"parse_brief, select_questions,<br/>verify_creative"| C["P3 · build_coverage_matrix<br/>(Python puro)"]
    C --> D["P3 · generate_personas<br/>LLM: personas + reparación"]
    D --> E{"P4 · validate_personas_deterministic<br/>(Python puro)"}
    E -->|"falla"| D
    E -->|"pasa"| F["_llm_consistency_check<br/>LLM: consistencia (informativo)"]
    F --> G["E3 · extract_ad<br/>LLM: extracción (modelo visión)"]
    G --> H["S2 · collect_responses<br/>LLM: respond × N personas (paralelo)"]
    H --> I{"S3 · aggregate<br/>(Python puro)"}
    I --> J["S4 · synthesize<br/>LLM: síntesis + reparación"]
    J --> K["S5 · critic<br/>LLM: crítico (solo auditoría)"]
    K --> M["runs_store.record<br/>(SQLite + miniatura)"]
    M --> L["Informe + PDF + recibos<br/>(puntuaciones congeladas antes de J)"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef ui fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class A0,S0 ui;
    class D,F,G,H,J,K llm;
    class B,C,E,I py;
```

<a id="quickstart"></a>
## Inicio rápido

### Opción 1: Docker Compose (recomendado)

Incluye automáticamente las librerías de WeasyPrint para PDF y persiste ajustes e historial en el volumen `adtestpro-data`:

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
docker compose up --build
```

*(Para desarrollo local con recarga en caliente, ejecuta `make dev`.)*

### Opción 2: Python local (`venv`)

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

*(La exportación PDF local requiere Pango/Cairo: `brew install pango` en macOS o `apt-get install libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi8` en Debian/Ubuntu.)*

### Configura y ejecuta tu primera evaluación

1. Abre `http://localhost:8000/settings`, añade tu clave de proveedor y pulsa **Test connection** (Base URL vacía usa **OpenRouter**; incluye preajustes para **OpenAI** y **Ollama** local).
2. Abre `http://localhost:8000/`, sube un PNG/JPEG (≤15 MB), completa el brief (o pulsa **Load sample brief**), elige hasta 5 rúbricas y ejecuta.
3. Comprueba estado en cualquier momento: `GET /health` y `GET /ready`.

<a id="configuration"></a>
## Configuración

| Variable | Obligatoria | Por defecto | Propósito |
|---|---|---|---|
| Clave de proveedor | vía UI | — | Gestionada en **Settings → Provider** (`settings.local.json` modo `0600` o llavero del SO); no se lee de `.env` |
| Base URL | vía UI | OpenRouter | Por clave en **Settings → Provider**; vacía resuelve a `https://openrouter.ai/api/v1` |
| `ADTESTPRO_AUTH_TOKEN` | no | — | Secreto compartido para HTTP Basic (navegador) y `Authorization: Bearer` (API). **Configúralo antes de exponer fuera de localhost** |
| `ADTESTPRO_MODEL` | no | `openai/gpt-4o-mini` | Modelo principal (con visión para extracción) |
| `ADTESTPRO_MODELS` | no | — | Lista separada por comas de modelos rotados por persona (cobertura multimodelo) |
| `ADTESTPRO_IMAGE_MODEL` | no | modelo principal | Modelo de visión dedicado para la extracción de imagen |
| `ADTESTPRO_MAX_CONCURRENCY` | no | `4` | Máximo de llamadas concurrentes al proveedor |
| `ADTESTPRO_TIMEOUT_S` | no | `60` | Tiempo límite por llamada en segundos |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | no | `300` | Presupuesto total de ejecución en segundos |
| `ALLOWED_ORIGINS` | no | `http://localhost:8000,…` | Orígenes CORS permitidos |
| `ADTESTPRO_LOG_LEVEL` | no | `INFO` | Nivel de logs en terminal |
| `ADTESTPRO_DATA_DIR` | no | raíz del repo | Directorio de `settings.local.json`, `preferences.json` y `adtestpro.db` (Docker usa `/data`) |
| `ADTESTPRO_DISABLE_KEYRING` | no | — | Pon `1` para desactivar el llavero del SO (headless/Docker/CI) |
| `ADTESTPRO_REVISION` | no | — | Revisión de código registrada en los recibos dentro de contenedores |
| `OPENAI_API_KEY` | no | — | Solo para ejecuciones en vivo de `benchmarks/evaluate.py` |

<a id="api"></a>
## API

```bash
curl -X POST http://localhost:8000/api/evaluations \
  -F product_description="Botella térmica reutilizable" \
  -F campaign_objective="Probar creatividad de lanzamiento" \
  -F age_min=25 -F age_max=40 \
  -F location="Madrid, España" \
  -F interests="running, café" \
  -F pain_points="falta de tiempo, residuos plásticos" \
  -F category_familiarity=casual \
  -F question_ids=attention,clarity,relevance \
  -F persona_count=12 \
  -F image=@ad.png
```

Devuelve un único `EvaluationResult` JSON con puntuaciones, temas, recomendaciones y traza completa. Documentación OpenAPI interactiva en `/docs`. Coste típico: **~$0.05–0.15** por ejecución de 12 personas × 3 preguntas.

<a id="self-hosting"></a>
## Autoalojamiento y seguridad

- **Solo loopback por defecto**: `docker-compose.yml` enlaza `127.0.0.1:8000:8000`.
- **Autenticación por token compartido**: define `ADTESTPRO_AUTH_TOKEN` antes de exponer la app fuera de localhost (HTTP Basic en navegador o `Bearer` en API; `/health` permanece abierto).
- **Protección CSRF y cabeceras**: comprobación same-origin (`Origin`/`Host` y `Sec-Fetch-Site`), CSP estricto, `X-Frame-Options: DENY`, `nosniff`, `no-referrer` y `Cache-Control: no-store`.
- **Una ejecución simultánea**: el historial se guarda en `adtestpro.db` dentro de `ADTESTPRO_DATA_DIR`; nunca se registran claves ni imágenes en logs. Consulta [SECURITY.md](SECURITY.md) para reportes de seguridad.

<a id="benchmarks-rigor"></a>
## Benchmarks y rigor

- [`benchmarks/README.md`](benchmarks/README.md) — protocolos PersonaBench / AdExtract-60 / AdScore-24 y umbrales bloqueados por datos humanos
- [`benchmarks/evaluate.py`](benchmarks/evaluate.py) — métricas, repetición en caché idéntica bit a bit (`replay-cached`), estabilidad (`replay-fresh`) y ablación de especificidad (`specificity`)
- **240 pruebas offline** (`python -m pytest tests/ -q`) ejecutan todo el pipeline, API, seguridad, informes y PDF sin red

<a id="research-grounding"></a>
## Base de investigación

Las personas incluyen contexto orientado a decisión (situación, alternativa actual, objeciones, pruebas necesarias, coste de cambio) basado en la evidencia de Park et al. (2024) y Argyle et al. (2022/23), funcionando como mecanismo de diferenciación anclado al brief y no como muestra representativa poblacional.

<a id="roadmap"></a>
## Hoja de ruta

| Capacidad | Estado |
|---|---|
| Panel de cobertura, extracción, 10 rúbricas, síntesis, crítico | **Disponible** |
| Creatividades estáticas: imagen, banner y diseño | **Disponible** |
| Tamaño de panel 1–25 y cobertura multimodelo | **Disponible** |
| Historial guardado, vista en vivo y exportación PDF | **Disponible** |
| Comparación A/B lado a lado | Planeado |
| GIF / vídeo corto (fotogramas muestreados) | Planeado |
| Endpoint ligero `POST /api/flash` para CI/CD | Planeado |
| Calibración con panel humano | **Bloqueado por datos humanos** |

<a id="contributing"></a>
## Contribuir

¡Issues y pull requests son bienvenidos! Consulta [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) y [CHANGELOG.md](CHANGELOG.md). Mantén el tono honesto del proyecto y acompaña cada nuevo comportamiento con pruebas offline.

<a id="license"></a>
## Licencia

AdTestPro tiene **licencia dual**:

- **Código abierto** — [GNU GPLv3](LICENSE). Gratis para usar, modificar y autoalojar si tu trabajo derivado distribuido también usa una licencia compatible con GPLv3.
- **Comercial** — necesaria para productos propietarios o uso comercial cerrado. Consulta [COMMERCIAL_LICENSE.md](COMMERCIAL_LICENSE.md), <https://adtest.pro/license> o escribe a <support@adtestpro.com>.

<p align="center">
  <a href="#quickstart"><strong>Empezar →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">Ver informe de ejemplo</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">Dar una estrella en GitHub</a>
</p>

Copyright (c) 2026 Ananya Pathak. Todos los derechos reservados.
