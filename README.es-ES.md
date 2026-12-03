<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — grupos de enfoque sintéticos para creatividades publicitarias" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>Grupos de enfoque sintéticos para creatividades publicitarias: una señal de
  selección rápida y honesta antes de encargar investigación con personas.</strong>
</p>

<p align="center">
  Prueba anuncios, banners y creatividades con un panel de cobertura de personas de IA,
  obtén puntuaciones vinculadas a evidencia con rúbricas estables y lee un informe listo
  para decidir. Autoalojado y con tus propias claves de proveedor.
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-blue" alt="Licencia: GPLv3 o comercial"></a>
  <img src="https://img.shields.io/badge/python-3.11-blue" alt="Python 3.11">
  <img src="https://img.shields.io/badge/tests-229%20offline-brightgreen" alt="229 pruebas offline">
  <img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="Hecho con FastAPI">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es-ES.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="#see-it-in-action"><strong>Verlo en acción</strong></a> ·
  <a href="#quickstart"><strong>Inicio rápido</strong></a> ·
  <a href="#license"><strong>Licencia</strong></a>
</p>

> **Aviso honesto.** AdTestPro produce evaluaciones de anuncios válidas según el esquema y
> vinculadas a evidencia. Es una señal experimental de selección de creatividades —no un
> sustituto de la investigación con personas— y no hace afirmaciones de CTR, ventas ni
> incremento causal.

[Verlo en acción](#see-it-in-action) · [Problema](#problem) · [Qué obtienes](#what-you-get) · [Cómo funciona](#how-it-works) · [Inicio rápido](#quickstart) · [Configuración](#configuration) · [API](#api) · [Autoalojamiento y seguridad](#self-hosting) · [Benchmarks y rigor](#benchmarks-rigor) · [Investigación](#research-grounding) · [Hoja de ruta](#roadmap) · [Equipo de OpenCode](#team) · [Licencia](#license)

<a id="see-it-in-action"></a>
## Verlo en acción

¿Quieres ver la salida completa antes de ejecutar nada? Abre un informe real:
**[Instantly — captación automatizada (PDF, panel de 25 personas)](examples/instantly-automated-outreach.pdf)** o
**[Presupuestos de reforma con IA (PDF, panel de 25 personas)](examples/ai-remodelling-estimates.pdf)**:
contexto de la ejecución, gráficos de resumen visual, puntuaciones por dimensión, temas de la
audiencia, extracción estructurada, panel de cobertura y metodología.

| Brief guiado | Definición de la audiencia |
|---|---|
| **Paso 1** — sube la creatividad con una vista previa local instantánea; se analiza una vez y nunca se almacena entre ejecuciones. | **Paso 2** — las personas se construyen solo a partir de lo que aportas: edades, ubicación, intereses, puntos de dolor, familiaridad y segmentación opcional. |
| ![Brief de evaluación guiado con vista previa local de la imagen](assets/screenshot-brief.png) | ![Formulario de definición de la audiencia](assets/screenshot-audience.png) |

| Preparación de la investigación | Estado pendiente honesto |
|---|---|
| **Paso 3** — elige hasta 5 preguntas de un banco de diez y dimensiona el panel (1–25 personas); el resumen de la ejecución refleja tu selección. | Sin barras de progreso falsas: una línea de estado y un cronómetro mientras las personas responden de forma independiente. |
| ![Preparación de la investigación con tarjetas de preguntas y tamaño del panel](assets/screenshot-research-setup.png) | ![Estado pendiente honesto mientras se ejecuta la evaluación](assets/screenshot-pending.png) |

<a id="problem"></a>
## El problema que resuelve AdTestPro

La investigación con personas es el patrón de referencia, pero tarda semanas y cuesta miles.
La revisión a ojo es instantánea, pero no está calibrada. AdTestPro se sitúa en medio:
**bucles de retroalimentación con la velocidad de un flash poll** que te permiten probar un
concepto creativo, obtener puntuaciones estructuradas de 1–25 personas de IA, iterar y repetir
antes de comprometerte con una costosa validación humana. Ejecuta el mismo brief con
creatividades distintas para comparar señales, o cambia una variable a la vez para aislar
qué mueve la aguja.

Úsalo para cribar varias direcciones con rapidez y llevar los candidatos más fuertes a un
panel humano, no para sustituir ese panel.

<a id="what-you-get"></a>
## Qué obtienes

| Capacidad | Qué obtienes |
|---|---|
| **Flujo de flash poll** | Subir → definir audiencia → puntuar → iterar. Un ciclo completo tarda 1–3 minutos. Cambia una variable a la vez para aislar qué mueve la aguja, o ejecuta el mismo brief con creatividades distintas para comparar señales. La comparación A/B estructurada está prevista en la [hoja de ruta](#roadmap). |
| **Panel de cobertura, no personas falsas** | Hasta 25 personas (12 por defecto) que abarcan tus puntos de dolor, intereses, familiaridad, sensibilidad al precio y postura de escéptico→receptivo, además de **especificidad relevante para la decisión**: cada persona recibe una situación concreta, un trabajo por realizar, su alternativa actual, objeciones, necesidades de prueba y coste de cambio. Cada dato se remonta a tu brief (`supplied`) o a una inferencia (`hypothesis + basis`). Sin nombres, sin historias personales, sin atributos sensibles. |
| **Separación entre observación e interpretación** | Texto visible (exacto), marca, afirmaciones, CTA con citas de evidencia y regiones de la imagen, mantenidos aparte de las lecturas de tono/simbolismo/persuasión. Si falta el logotipo, el precio o el CTA, se mantiene `unknown`, nunca se inventa. |
| **Rúbricas estables de 1–5** | Un banco de diez rúbricas —atención, claridad, relevancia, credibilidad, intención de acción, notoriedad de marca, diferenciación, respuesta emocional, memorabilidad y suficiencia de información—, cada una con anclas de comportamiento; elige hasta cinco por ejecución. El desacuerdo amplía el rango en lugar de diluirlo con promedios; las opiniones minoritarias sobreviven a la síntesis por construcción. |
| **Diversificación entre modelos** | Un grupo opcional `ADTESTPRO_MODELS` rota modelos entre las personas durante la puntuación, para que los sesgos de un único proveedor no dominen todos los juicios. La extracción de imágenes usa un modelo de visión dedicado. Los modelos por llamada se registran en los comprobantes. |
| **Comprobantes** | Cada ejecución registra IDs de modelo, hashes de prompt, uso de tokens, latencia, reparaciones, avisos y revisión del código. La repetición en caché es determinista bit a bit. |
| **Claves de proveedor y modelos autoalojados** | Desde la pestaña **Settings**, añade / edita / activa / revela / elimina claves de proveedor con nombre (cada una con su propia Base URL) y elige el modelo principal, el grupo de puntuación y el modelo de imagen entre las casillas probadas. Los secretos permanecen en el `settings.local.json` ignorado por git (permisos 0600) o en el llavero de tu sistema operativo; las claves nunca se leen desde `.env`. |
| **Informe visual + exportación a PDF** | Medias por dimensión ordenadas (±1 sd), distribuciones de valoraciones, un mapa de calor persona×dimensión, un radar de perfil, composición del panel, sentimiento por tema, mezcla de modelos y confianza de la evidencia, todo en HTML/CSS plano, de modo que el **PDF** de un clic lleva los mismos datos que la página. |
| **Interfaz profesional para operadores** | Formulario guiado de tres pasos, vista previa local de la imagen, validación a nivel de campo, estado pendiente honesto e informe listo para decidir con distribuciones y anclas de evidencia. Claro/oscuro, accesible por teclado, sin dependencias de CDN. |

<a id="how-it-works"></a>
## Cómo funciona — Flash Poll (panel de preguntas fijas)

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

Las etapas azules son llamadas acotadas a un LLM (una pasada de reparación cada una, totalmente
trazadas); las verdes son Python puro; las moradas son la puerta de Settings/proveedor. La
ejecución solo comienza cuando hay una clave almacenada activa (`/ready`); el paso de agregación
congela las puntuaciones antes de la síntesis y de la ejecución del crítico: el modelo puede
contextualizar las cifras, pero nunca moverlas. La comprobación de consistencia es solo
consultiva (avisa, nunca bloquea); el fan-out de respuestas lanza N llamadas en paralelo (de 4 en
4), cada una etiquetada con su modelo del grupo. Toda ejecución terminal se registra después en
SQLite local para el historial.

**Resiliencia.** Cada etapa de LLM está limitada a tres llamadas al proveedor: si el modelo
rechaza `json_schema`/`json_object`, el adaptador descarta el formato de respuesta y aun así
reserva una reparación de esquema que lleva el error de validación. La salida de extracción
ligeramente malformada se rescata (un valor sin evidencia se rebaja a `unknown` con un aviso
visible) en lugar de hacer fallar toda la ejecución, y un fallo del modelo de imagen se reintenta
una vez con el modelo principal. La generación de personas solo se regenera ante fallos de
restricciones duras: la falta de una base de especificidad es un aviso, y los campos de cobertura
se estampan desde las ranuras. El acceso al llavero está acotado para que un llavero bloqueado o
sin interfaz nunca bloquee el arranque; pon `ADTESTPRO_DISABLE_KEYRING=1` para omitirlo por
completo.

<a id="quickstart"></a>
## Inicio rápido

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abre `http://localhost:8000/settings`, añade tu clave de proveedor y actívala. Una Base URL
en blanco se resuelve a **OpenRouter** (`https://openrouter.ai/api/v1`); usa
`https://api.openai.com/v1` para una clave directa de OpenAI. Las claves se guardan en el
`settings.local.json` ignorado por git (permisos 0600); las claves de `.env` no se leen.

Los modelos también se eligen aquí, en la sección **Models** de la pestaña **Settings**: el
modelo de texto principal, un grupo de puntuación opcional (las casillas probadas), el modelo
de imagen y el tiempo de espera por llamada; no hacen falta archivos de entorno.

Después abre `http://localhost:8000/`, rellena el brief, sube un PNG/JPEG (≤15MB), elige hasta
5 preguntas del banco de diez rúbricas, define el tamaño del panel y ejecuta. `GET /ready` informa `{"ready": true}` cuando
está configurado; `GET /health` es la sonda de actividad offline.

Cada ejecución almacenada puede descargarse como **PDF** desde la página del informe o desde la
lista de ejecuciones: las mismas secciones, cifras y gráficos que la página, maquetados para
imprimir. La exportación a PDF usa WeasyPrint; necesita las bibliotecas de sistema pango/cairo
(la imagen de Docker las instala; en macOS, `brew install pango`). Si faltan, el botón se oculta
y la ruta devuelve 503, así que la aplicación sigue funcionando.

Docker es la forma recomendada de autoalojarlo: consulta [Autoalojamiento y seguridad](#self-hosting).

<a id="configuration"></a>
## Configuración

| Variable | ¿Obligatoria? | Valor por defecto | Propósito |
|---|---|---|---|
| Clave de proveedor | vía UI | — | Añadir/activar en **Settings → Provider**; se guarda en `settings.local.json`, no se lee desde `.env` |
| Base URL | vía UI | OpenRouter | Por clave en **Settings → Provider**; en blanco se resuelve a `https://openrouter.ai/api/v1`. La variable `ADTESTPRO_BASE_URL` solo aplica a la CLI de benchmarks |
| `OPENAI_API_KEY` | no | — | Solo la usan las ejecuciones en vivo de `benchmarks/evaluate.py` y otros consumidores directos de `llm.shared_client` |
| `ADTESTPRO_MODEL` | no | `openai/gpt-4o-mini` | ID del modelo principal (con visión para la extracción). Se define en **Settings → Models** o por entorno; OpenRouter usa IDs `vendor/model` |
| `ADTESTPRO_MODELS` | no | — | Grupo separado por comas que se rota entre personas durante la puntuación (la diversificación contra sesgos). Elige las casillas probadas en **Settings → Models**, o por entorno |
| `ADTESTPRO_IMAGE_MODEL` | no | modelo principal | Modelo de visión dedicado para la única llamada de extracción de imagen; debe aceptar entradas de imagen. Se define en **Settings → Models** o por entorno |
| `ADTESTPRO_MAX_CONCURRENCY` | no | `4` | Máximo de llamadas concurrentes al proveedor |
| `ADTESTPRO_TIMEOUT_S` | no | `60` | Tiempo de espera por llamada (usa 120+ para generaciones estructuradas de ~6k tokens) |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | no | `300` | Presupuesto de tiempo total por ejecución |
| `ALLOWED_ORIGINS` | no | `http://localhost:8000,…` | Lista blanca de CORS |
| `ADTESTPRO_LOG_LEVEL` | no | `INFO` | Nivel de registro en terminal |
| `ADTESTPRO_DATA_DIR` | no | raíz del repositorio | Dónde viven `settings.local.json`, `preferences.json` y `adtestpro.db`. Docker define `/data`, un volumen con nombre, para que los ajustes y el historial sobrevivan a las reconstrucciones |
| `ADTESTPRO_DISABLE_KEYRING` | no | — | Ponlo a `1` para omitir por completo el llavero del sistema (sin interfaz/CI/llaveros bloqueados); los secretos se quedan en el archivo de ajustes 0600 |
| `ADTESTPRO_REVISION` | no | — | Revisión del código estampada en los comprobantes cuando git no está disponible (contenedores) |

**Configuración de modelos** — se define en la sección **Models** de la pestaña **Settings**, o
mediante variables de entorno (los valores de la interfaz tienen prioridad sobre el entorno):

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

Devuelve un único `EvaluationResult`: `status`, `brief`, `personas`, `extraction`,
`responses`, `scores.per_question` (media, mediana, desviación típica, distribución, desacuerdo),
`themes`, `recommendations`, `uncertainty` y una `trace` completa de las llamadas al proveedor.
La cabecera opcional `Idempotency-Key` permite repetir de forma segura. Contratos completos:
`/openapi.json`; documentación interactiva en `/docs`.

Coste: ~$0.05–0.15 por una ejecución de 12 personas × 3 preguntas; la cifra escala con el
tamaño del panel y el número de preguntas.

<a id="self-hosting"></a>
## Autoalojamiento y seguridad

### Docker

**Con Docker Compose (recomendado):**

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

**Con Docker a secas (sin compose):**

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

Docker conserva los ajustes, las entradas recordadas y el historial de ejecuciones en el volumen
con nombre `adtestpro-data` (montado en `/data`), de modo que reconstruir no reinicia tu
configuración. El formulario de evaluación recuerda tu brief, el tamaño del panel y las preguntas
elegidas entre ejecuciones (la imagen subida nunca se guarda); usa **Clear saved inputs** para
olvidarlas.

### Ajustes e historial de ejecuciones

- **Settings** (barra de navegación) — secciones **Provider** y **Models**: gestiona claves de
  proveedor con nombre (**añadir / editar / activar / revelar / eliminar**), cada una con su
  propia Base URL; en la misma página elige el modelo de texto principal, un grupo de puntuación
  opcional (solo modelos probados), el modelo de imagen y el tiempo de espera por llamada, además
  de una prueba de conexión con un clic sobre la clave activa. Por defecto los secretos se guardan
  en el `settings.local.json` ignorado por git (permisos 0600) o en el **llavero del sistema
  operativo** (Keychain / Credential Manager / Secret Service) cuando ese interruptor está
  activado y el paquete `keyring` está instalado. Las claves de proveedor nunca se leen desde
  `.env`; esa ruta de entorno sigue existiendo para la CLI de benchmarks.
- **Runs** (barra de navegación): toda evaluación terminal —navegador o API, éxito o
  fallo— se registra en SQLite local (`data/adtestpro.db`, solo biblioteca estándar) con su
  informe completo y su miniatura. Las claves nunca se almacenan.
- **Una evaluación a la vez.** Mientras hay una ejecución activa, cada visita a `/` se redirige a
  `/runs/{id}/live`: etapa, personas que han respondido y una barra de progreso. Salir o cerrar
  la pestaña no pierde la ejecución; sigue en el servidor y se registra al terminar. Un segundo
  envío se redirige (navegador) o se rechaza con `409` (API). Las ejecuciones por API ocupan la
  misma ranura, así que la interfaz y la API nunca se ejecutan a la vez.
- Suposición de un solo usuario: AdTestPro es autoalojado y de un solo usuario, sin capa de
  autenticación; los ajustes y el historial son globales del servidor, así que varios usuarios
  concurrentes los compartirían. El aislamiento multiusuario requiere autenticación y queda
  fuera del alcance.

### Notas de seguridad

Nunca hagas commit de `.env` ni de `settings.local.json`. Las claves de proveedor las gestiona la
interfaz de Settings: se guardan en `settings.local.json` (permisos 0600) o, cuando está activado,
en el llavero del sistema operativo, y no se leen desde el entorno. La aplicación nunca registra
claves, prompts, imágenes ni perfiles de personas: los registros de ejecución contienen
exclusivamente IDs, tiempos por etapa y recuentos de tokens.

### Adquisición y licencias

AdTestPro tiene **doble licencia**: código abierto bajo **GPLv3**, o una **licencia comercial**
(por desarrollador / equipo / organización) para uso propietario. Consulta la
[Licencia](#license) para los términos exactos y los datos de contacto.

<a id="benchmarks-rigor"></a>
## Benchmarks y rigor

- `benchmarks/README.md` — protocolos PersonaBench / AdExtract-60 / AdScore-24, umbrales de
  puerta y qué está bloqueado por datos humanos
- `benchmarks/evaluate.py` — métricas + repetición determinista (`replay-cached`, `replay-fresh`)
  + la ablación de personas genéricas frente a específicas (`specificity --brief … --image …`)
- 229 pruebas offline (`pytest tests/`) ejecutan la tubería completa sobre fixtures sin red

<a id="research-grounding"></a>
## Base de investigación

**Especificidad de las personas.** Las personas se hacen *relevantes para la decisión* —situación
concreta, objeciones, necesidades de prueba, coste de cambio— en lugar de decorativas. Esto sigue
la evidencia: los agentes fundamentados en autorregistros ricos alcanzan el 82–86 % de la
consistencia test–retest de los propios participantes, frente al **74 % con solo datos
demográficos**, pero las ganancias **se estabilizan** una vez que hay evidencia suficiente del
dominio (Park et al., 2024); y condicionar con historias sociodemográficas detalladas y *reales*
reproduce las distribuciones de respuesta de los subgrupos humanos, mientras que el detalle no
fundamentado corre el riesgo de amplificar estereotipos (Argyle et al., 2022/23). Por eso la
especificidad es un **mecanismo de diferenciación fundamentado en el brief**, no una afirmación
de representatividad: el panel sigue siendo un panel de cobertura, y la ablación genérico frente a
específico (`benchmarks/evaluate.py specificity`) mide si realmente aumenta la dispersión de
respuesta y la utilización de atributos. Las comprobaciones de especificidad son **avisos
consultivos** (nunca rechazan una ejecución), y la cobertura de dolor/interés se **estampa en el
servidor desde las ranuras de cobertura**, de modo que paráfrasis o erratas en el brief no pueden
invalidar un panel que por lo demás es bueno.

<details>
<summary><strong>Académicas (las más citadas primero)</strong></summary>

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
<summary><strong>Industria / divulgación</strong></summary>

9. Microsoft TinyTroupe — <https://github.com/microsoft/TinyTroupe>
10. I Asked 100 AI Agents to Judge an Ad (Every.to, 2025) — <https://every.to/also-true-for-humans/how-i-made-ai-think-like-a-focus-group>
11. Evidenza / Toluna Instant / SyntheticUsers + FishDog — <https://www.evidenza.ai/>
12. your-ai-focus-group (OSS near-clone) — <https://github.com/shagghiesuperstar/your-ai-focus-group>

</details>

<a id="roadmap"></a>
## Hoja de ruta

| Capacidad | Estado |
|---|---|
| Panel de cobertura, extracción, puntuación por rúbrica, síntesis, crítico | **Disponible** |
| Tipos de creatividad estáticos: anuncio de imagen, banner de display (escala de ranura), composición de diseño | **Disponible** |
| GIF / vídeo corto (fotogramas muestreados, solo visual) | Planificado |
| Tamaño de panel definido por el usuario (1–25) | **Disponible** |
| Diversificación multimodelo contra sesgos | **Disponible** |
| Ejecuciones guardadas / historial / URL de informes compartibles | **Disponible** |
| Comparación A/B de creatividades en paralelo | Planificado — ejecuta el mismo brief con dos creatividades, compara puntuaciones, distribuciones y evidencia en una sola vista |
| Endpoint de API de flash poll | Planificado — `POST /api/flash` devuelve puntuaciones sin la interfaz, para integrarlas en CI/CD o en flujos de construcción de anuncios |
| Calibración con paneles humanos para las puertas de benchmark | **Bloqueado por datos humanos** |

<a id="team"></a>
## Equipo de desarrollo de OpenCode

Este repositorio incluye un equipo de OpenCode local al proyecto para trabajo de desarrollo
acotado:

```text
/team Audit the v2 branch and propose the next implementation task
/team Add a regression test for the active-run 409 response
```

La persona líder del equipo coordina un planificador de solo lectura, ingenieros aislados, un
revisor de solo lectura y un integrador. Los cambios candidatos viven bajo el directorio ignorado
`.adtestpro-team/worktrees/`; el árbol de trabajo principal permanece limpio hasta que apruebes
una fusión. Los contratos y la evidencia se guardan en `.adtestpro-team/runs/`. Haz commit de la
configuración antes de la primera ejecución; el líder se niega a empezar desde un árbol de trabajo
sucio.

La puerta por defecto es la suite de CI offline más la compilación de bytecode. Las llamadas a
proveedores en vivo, los benchmarks nuevos y las puertas basadas en datos humanos siguen siendo
manuales. Los agentes del equipo no pueden fusionar, hacer push, etiquetar ni publicar; las rutas
de secretos están denegadas y el acceso al shell está en una lista blanca estricta.

## Contribuciones

Las issues y los PR son bienvenidos. Mantén el tono honesto del proyecto: sin afirmaciones
infladas, y cada nuevo comportamiento de puntuación llega con pruebas offline.

<a id="license"></a>
## Licencia

AdTestPro tiene **doble licencia**:

- **Código abierto** — [GNU GPLv3](LICENSE). Uso, modificación y autoalojamiento gratuitos si tu
  proyecto también se publica bajo una licencia compatible con GPLv3.
- **Comercial** — necesaria para productos propietarios, sitios, proyectos y aplicaciones
  comerciales en los que mantienes tu código privado, incluidos los productos que vendes. Hay
  niveles por desarrollador, por equipo y por organización en
  <https://adtestpro.com/license> o mediante support@adtestpro.com.

<a id="cta"></a>
## Empieza a cribar en minutos, no en semanas

Clona el repositorio, ejecuta el Inicio rápido, añade una clave de proveedor en **Settings** y
prueba tu próxima creatividad con una audiencia sintética. Es de código abierto y autoalojado, así
que puedes probar todo el flujo antes de comprometerte con un panel humano, o con una licencia
comercial.

<p align="center">
  <a href="#quickstart"><strong>Empezar →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">Leer un informe de ejemplo</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">Dejar una estrella</a>
</p>

Copyright (c) 2026 Ananya Pathak. All rights reserved.
