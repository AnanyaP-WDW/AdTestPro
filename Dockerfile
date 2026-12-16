# syntax=docker/dockerfile:1
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ARG ADTESTPRO_REVISION=
ENV ADTESTPRO_REVISION=${ADTESTPRO_REVISION}
# Settings, preferences, and run history live here; mount a volume to persist.
ENV ADTESTPRO_DATA_DIR=/data
# Headless container: there is no OS keychain or session bus here. Keys live in
# the /data volume (0600). Probing SecretService would import a native crypto
# stack that can kill the process, which a Python timeout cannot catch.
ENV ADTESTPRO_DISABLE_KEYRING=1
RUN mkdir -p /data

# WeasyPrint (PDF export) needs pango/cairo at runtime; DejaVu gives it fonts.
RUN apt-get update && apt-get install -y --no-install-recommends \
      libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 \
      libffi8 shared-mime-info fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Deps first: app and asset edits reuse this layer; only requirements.txt busts it.
# The pip cache lives in the mount, not in the image.
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt

# Explicit copy set: app/ holds code, templates, static, and prompts; assets/logo.svg
# is inlined into the PDF cover. No COPY . .
COPY app/ ./app/
COPY assets/logo.svg ./assets/logo.svg

EXPOSE 8000

# Stdlib healthcheck (curl is not in slim); shell-form CMD kept minimal.
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health', timeout=5).status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
