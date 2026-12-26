#!/usr/bin/env bash
# AdTestPro self-host installer — transparent, single-file, zero obfuscation.
# Usage:
#   curl -fsSL https://adtest.pro/install.sh | bash
#   curl -fsSL https://adtest.pro/install.sh | bash -s -- --help
#
# Source of truth: https://github.com/AnanyaP-WDW/AdTestPro/blob/main/scripts/install.sh

set -euo pipefail

# ---------------------------------------------------------------------------
# Defaults (override via CLI flags or environment variables)
# ---------------------------------------------------------------------------
DEFAULT_IMAGE="ghcr.io/ananyap-wdw/adtestpro:latest"
DEFAULT_REPO_URL="https://github.com/AnanyaP-WDW/AdTestPro.git"
DEFAULT_REPO_BRANCH="main"
DEFAULT_BIND="127.0.0.1"
DEFAULT_PORT="8000"
PROJECT_NAME="adtestpro"
CONTAINER_NAME="adtestpro"
VOLUME_NAME="adtestpro-data"
NETWORK_NAME="adtestpro-network"

ACTION="install"
INSTALL_DIR="${ADTESTPRO_DIR:-${HOME}/.adtestpro}"
BIND="${ADTESTPRO_BIND:-}"
PORT="${ADTESTPRO_PORT:-}"
AUTH_TOKEN="${ADTESTPRO_AUTH_TOKEN:-}"
IMAGE="${ADTESTPRO_IMAGE:-}"
REPO_URL="${ADTESTPRO_REPO_URL:-${DEFAULT_REPO_URL}}"
REPO_BRANCH="${ADTESTPRO_REPO_BRANCH:-${DEFAULT_REPO_BRANCH}}"
HEALTH_TIMEOUT="${ADTESTPRO_HEALTH_TIMEOUT:-60}"

BIND_SET=0
PORT_SET=0
TOKEN_SET=0
IMAGE_SET=0
BUILD_MODE=0
BUILD_SET=0
PURGE_DATA=0
ASSUME_YES=0
TOKEN_GENERATED=0
TMP_ENV=""
TMP_COMPOSE=""

cleanup_tmp() {
  [ -n "$TMP_ENV" ] && rm -f "$TMP_ENV" 2>/dev/null || true
  [ -n "$TMP_COMPOSE" ] && rm -f "$TMP_COMPOSE" 2>/dev/null || true
}
trap cleanup_tmp EXIT

[ -n "$BIND" ] && BIND_SET=1
[ -n "$PORT" ] && PORT_SET=1
[ -n "$AUTH_TOKEN" ] && TOKEN_SET=1
[ -n "$IMAGE" ] && IMAGE_SET=1

# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------
info() { printf '[adtestpro] %s\n' "$*"; }
warn() { printf '[adtestpro] WARNING: %s\n' "$*" >&2; }
err()  { printf '[adtestpro] ERROR: %s\n' "$*" >&2; }
die()  { err "$*"; exit 1; }

usage() {
  cat <<'EOF'
AdTestPro Self-Host Installer

Usage:
  install.sh [OPTIONS]
  curl -fsSL https://adtest.pro/install.sh | bash
  curl -fsSL https://adtest.pro/install.sh | bash -s -- [OPTIONS]

Actions (default: install):
  --update               Pull latest image (or rebuild) and recreate container; keeps /data
  --uninstall            Stop and remove container/network (prompts before deleting /data)

Options:
  --bind <addr>          Host bind address (default: 127.0.0.1)
  --port <port>          Host port (default: 8000)
  --auth-token <token>   Shared auth token for HTTP Basic / Bearer
                         (auto-generated when binding beyond localhost)
  --dir <path>           Install directory (default: ~/.adtestpro; env: ADTESTPRO_DIR)
  --image <ref>          Container image (default: ghcr.io/ananyap-wdw/adtestpro:latest)
  --tag <tag>            GHCR tag shorthand (ghcr.io/ananyap-wdw/adtestpro:<tag>)
  --build                Build Docker image locally from source instead of pulling GHCR
  --purge                With --uninstall: opt in to deleting persistent adtestpro-data volume
  -y, --yes              Skip interactive prompts (with --uninstall, keeps /data unless --purge)
  -h, --help             Show this help message

Examples:
  # Local install (loopback only on http://127.0.0.1:8000)
  curl -fsSL https://adtest.pro/install.sh | bash

  # LAN / server install (auto-generates a 256-bit ADTESTPRO_AUTH_TOKEN)
  curl -fsSL https://adtest.pro/install.sh | bash -s -- --bind 0.0.0.0 --port 8080

  # Build locally from source instead of pulling GHCR
  curl -fsSL https://adtest.pro/install.sh | bash -s -- --build

  # Update existing installation (preserves config and /data)
  curl -fsSL https://adtest.pro/install.sh | bash -s -- --update

  # Uninstall (asks before deleting /data)
  curl -fsSL https://adtest.pro/install.sh | bash -s -- --uninstall
EOF
}

# ---------------------------------------------------------------------------
# Validation & formatting helpers
# ---------------------------------------------------------------------------
validate_port() {
  local p="$1"
  case "$p" in
    ''|*[!0-9]*) die "Invalid port '$p': must be an integer between 1 and 65535." ;;
  esac
  # Strip leading zeros before numeric comparison (avoid octal interpretation).
  local num=$((10#$p))
  if [ "$num" -lt 1 ] || [ "$num" -gt 65535 ]; then
    die "Invalid port '$p': must be between 1 and 65535."
  fi
}

strip_brackets() {
  local v="$1"
  v="${v#\[}"
  v="${v%\]}"
  printf '%s' "$v"
}

validate_bind() {
  local raw="$1"
  local b
  b="$(strip_brackets "$raw")"
  [ -n "$b" ] || die "Bind address cannot be empty."

  if [ "$b" = "localhost" ]; then
    return 0
  fi

  # Strict IPv4 check: four 0-255 octets.
  if printf '%s\n' "$b" | grep -Eq '^[0-9]{1,3}(\.[0-9]{1,3}){3}$'; then
    local IFS='.'
    local octet
    # shellcheck disable=SC2086
    set -- $b
    for octet in "$@"; do
      if [ $((10#$octet)) -gt 255 ]; then
        die "Invalid IPv4 bind address '$raw'."
      fi
    done
    return 0
  fi

  # Strict IPv6 literal check (hex digits and colons, must contain at least one colon).
  if printf '%s\n' "$b" | grep -Eq '^[0-9A-Fa-f:]+$' && printf '%s\n' "$b" | grep -q ':'; then
    return 0
  fi

  die "Invalid bind address '$raw': expected 'localhost', an IPv4 address, or an IPv6 address."
}

validate_token() {
  local t="$1"
  [ -n "$t" ] || die "Auth token cannot be empty."
  case "$t" in
    *$'\n'*|*$'\r'*) die "Auth token must not contain newline characters." ;;
  esac
}

validate_positive_int() {
  local label="$1"
  local val="$2"
  case "$val" in
    ''|*[!0-9]*) die "Invalid ${label} '${val}': must be a positive integer." ;;
  esac
  if [ $((10#$val)) -lt 1 ]; then
    die "Invalid ${label} '${val}': must be at least 1."
  fi
}

validate_install_dir() {
  local d="$1"
  [ -n "$d" ] || die "Install directory cannot be empty."
  # Normalize trailing slashes (except root "/").
  while [ "$d" != "/" ] && [ "${d%/}" != "$d" ]; do
    d="${d%/}"
  done
  if [ "$d" = "/" ] || [ "$d" = "$HOME" ]; then
    die "Refusing unsafe install directory '$d'. Use a dedicated subdirectory such as ~/.adtestpro or /opt/adtestpro."
  fi
  INSTALL_DIR="$d"
}

validate_image() {
  local img="$1"
  [ -n "$img" ] || die "Image reference cannot be empty."
  case "$img" in
    *[[:space:]]*|*$'\n'*|*$'\r'*|*\"*|*\'*|*:)
      die "Invalid image reference '$img'."
      ;;
  esac
}

is_loopback() {
  local b
  b="$(strip_brackets "$1")"
  case "$b" in
    127.0.0.1|localhost|::1|127.*) return 0 ;;
    *) return 1 ;;
  esac
}

format_host_port() {
  local b
  b="$(strip_brackets "$1")"
  local p="$2"
  case "$b" in
    *:*) printf '[%s]:%s' "$b" "$p" ;;
    *)   printf '%s:%s' "$b" "$p" ;;
  esac
}

generate_token() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 32
    return 0
  fi
  if command -v python3 >/dev/null 2>&1; then
    python3 -c 'import secrets; print(secrets.token_hex(32))'
    return 0
  fi
  if [ -r /dev/urandom ]; then
    head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'
    printf '\n'
    return 0
  fi
  die "Unable to generate a random auth token (need openssl, python3, or /dev/urandom). Pass --auth-token explicitly."
}

# ---------------------------------------------------------------------------
# Safe .env read/write (never `source`s .env)
# ---------------------------------------------------------------------------
encode_env_value() {
  local val="$1"
  # Safe bare tokens need no quoting.
  if printf '%s\n' "$val" | grep -Eq '^[][A-Za-z0-9._:@/,+-]*$'; then
    printf '%s' "$val"
    return 0
  fi
  # Single quotes prevent Docker Compose $VAR interpolation if no single quote is present.
  case "$val" in
    *\'*)
      # Escape backslash, double quote, and dollar for double-quoted .env value.
      val="${val//\\/\\\\}"
      val="${val//\"/\\\"}"
      val="${val//\$/\\\$}"
      printf '"%s"' "$val"
      ;;
    *)
      printf "'%s'" "$val"
      ;;
  esac
}

decode_env_value() {
  local raw="$1"
  case "$raw" in
    \'*\')
      raw="${raw#\'}"
      raw="${raw%\'}"
      printf '%s' "$raw"
      ;;
    \"*\")
      raw="${raw#\"}"
      raw="${raw%\"}"
      # Unescape \$ \" \\ in order without executing anything.
      raw="${raw//\\\$/\$}"
      raw="${raw//\\\"/\"}"
      raw="${raw//\\\\/\\}"
      printf '%s' "$raw"
      ;;
    *)
      printf '%s' "$raw"
      ;;
  esac
}

read_env_value() {
  local file="$1"
  local key="$2"
  [ -f "$file" ] || return 0
  local line
  local found=""
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      "${key}="*)
        found="${line#"${key}="}"
        ;;
    esac
  done < "$file"
  decode_env_value "$found"
}

# ---------------------------------------------------------------------------
# Prerequisite & port checks
# ---------------------------------------------------------------------------
check_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    die "Docker is not installed. Install Docker first: https://docs.docker.com/get-docker/"
  fi

  if ! docker compose version >/dev/null 2>&1; then
    die "Docker Compose v2 plugin ('docker compose') is required. See: https://docs.docker.com/compose/install/"
  fi

  if ! docker info >/dev/null 2>&1; then
    local os_name
    os_name="$(uname -s 2>/dev/null || echo unknown)"
    if [ "$os_name" = "Darwin" ]; then
      die "Cannot connect to the Docker daemon. Start Docker Desktop and retry."
    fi
    die "Cannot connect to the Docker daemon. Ensure dockerd is running and your user has permission (e.g. 'sudo usermod -aG docker \$USER' or run with sudo)."
  fi
}

check_container_ownership() {
  if ! docker ps -a --filter "name=^/${CONTAINER_NAME}$" --format '{{.Names}}' 2>/dev/null | grep -qx "$CONTAINER_NAME"; then
    return 0
  fi
  local proj
  proj="$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' "$CONTAINER_NAME" 2>/dev/null || true)"
  if [ "$proj" != "$PROJECT_NAME" ]; then
    die "An existing container named '${CONTAINER_NAME}' is not managed by this installer (compose project: '${proj:-none}'). Remove it first with 'docker rm -f ${CONTAINER_NAME}' and retry."
  fi
}

own_container_uses_port() {
  local port="$1"
  local ports
  ports="$(docker ps --filter "name=^/${CONTAINER_NAME}$" --format '{{.Ports}}' 2>/dev/null || true)"
  [ -n "$ports" ] && printf '%s\n' "$ports" | grep -Eq "(:|\])${port}->"
}

port_in_use_by_other() {
  local bind
  bind="$(strip_brackets "$1")"
  local port="$2"

  if own_container_uses_port "$port"; then
    return 1
  fi

  # 1. Linux iproute2 ss (sees all users' listening sockets via kernel netlink).
  if command -v ss >/dev/null 2>&1; then
    local ss_out
    if ss_out="$(ss -H -ltn 2>/dev/null)"; then
      if [ -n "$ss_out" ]; then
        local addr
        while IFS= read -r addr; do
          [ -n "$addr" ] || continue
          case "$addr" in
            *":${port}")
              local host_part="${addr%:*}"
              host_part="$(strip_brackets "$host_part")"
              if [ "$host_part" = "0.0.0.0" ] || [ "$host_part" = "*" ] || [ "$host_part" = "::" ] \
                || [ "$bind" = "0.0.0.0" ] || [ "$bind" = "::" ] \
                || [ "$host_part" = "$bind" ] \
                || { [ "$bind" = "localhost" ] && { [ "$host_part" = "127.0.0.1" ] || [ "$host_part" = "::1" ]; }; }; then
                return 0
              fi
              ;;
          esac
        done <<EOF
$(printf '%s\n' "$ss_out" | awk '{print $4}')
EOF
      fi
      return 1
    fi
  fi

  # 2. lsof (macOS & Linux). Note: non-root lsof cannot see root-owned listeners,
  #    so only return early when a conflict IS found; otherwise fall through to bind().
  if command -v lsof >/dev/null 2>&1; then
    local lsof_out
    lsof_out="$(lsof -nP -iTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)"
    if [ -n "$lsof_out" ]; then
      local count
      count="$(printf '%s\n' "$lsof_out" | wc -l | tr -d ' ')"
      if [ "$count" -gt 1 ]; then
        return 0
      fi
    fi
  fi

  # 3. python3 direct kernel socket bind test (catches root-owned listeners without privileges).
  if command -v python3 >/dev/null 2>&1; then
    if ! python3 - "$bind" "$port" <<'PY' 2>/dev/null
import socket, sys
bind, port = sys.argv[1], int(sys.argv[2])
if bind == "localhost":
    bind = "127.0.0.1"
family = socket.AF_INET6 if ":" in bind else socket.AF_INET
s = socket.socket(family, socket.SOCK_STREAM)
try:
    s.bind((bind, port))
except OSError:
    sys.exit(1)
finally:
    s.close()
PY
    then
      return 0
    fi
    return 1
  fi

  # 4. netstat fallback (when neither ss nor python3 is available).
  if command -v netstat >/dev/null 2>&1; then
    if netstat -ltn 2>/dev/null | awk '{print $4}' | grep -Eq "(:|\.)${port}$"; then
      return 0
    fi
    return 1
  fi

  return 1
}

check_port_available() {
  local bind="$1"
  local port="$2"
  if port_in_use_by_other "$bind" "$port"; then
    die "Port ${port} is already in use on ${bind}. Free port ${port} or re-run with '--port <other_port>'."
  fi
}

# ---------------------------------------------------------------------------
# Build source helpers (--build fallback)
# ---------------------------------------------------------------------------
detect_local_repo() {
  # Check current working directory first.
  if [ -f "${PWD}/Dockerfile" ] && [ -f "${PWD}/app/main.py" ]; then
    printf '%s' "$PWD"
    return 0
  fi

  # Check parent directory of script when executed from disk (not piped via stdin).
  if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
    local script_dir repo_dir
    script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    repo_dir="$(cd "${script_dir}/.." && pwd)"
    if [ -f "${repo_dir}/Dockerfile" ] && [ -f "${repo_dir}/app/main.py" ]; then
      printf '%s' "$repo_dir"
      return 0
    fi
  fi

  return 1
}

BUILD_CONTEXT=""

prepare_build_context() {
  local existing_ctx="${1:-}"
  local managed_src="${INSTALL_DIR}/src"

  if [ -n "$existing_ctx" ] && [ -f "${existing_ctx}/Dockerfile" ] && [ -f "${existing_ctx}/app/main.py" ]; then
    if [ "$existing_ctx" = "$managed_src" ] && [ -d "${managed_src}/.git" ] && command -v git >/dev/null 2>&1; then
      info "Updating source checkout in ${managed_src}..."
      git -C "$managed_src" pull --ff-only
    fi
    BUILD_CONTEXT="$existing_ctx"
    return 0
  fi

  local local_repo
  if local_repo="$(detect_local_repo)"; then
    info "Using local AdTestPro checkout at ${local_repo} for --build."
    BUILD_CONTEXT="$local_repo"
    return 0
  fi

  if ! command -v git >/dev/null 2>&1; then
    die "--build requires 'git' when run outside an AdTestPro checkout. Install git or run without --build."
  fi

  mkdir -p "$INSTALL_DIR"
  if [ -d "${managed_src}/.git" ]; then
    info "Updating source checkout in ${managed_src}..."
    git -C "$managed_src" pull --ff-only
  else
    rm -rf "$managed_src"
    info "Cloning AdTestPro (${REPO_BRANCH}) into ${managed_src}..."
    git clone --depth 1 --branch "$REPO_BRANCH" "$REPO_URL" "$managed_src"
  fi
  BUILD_CONTEXT="$managed_src"
}

# ---------------------------------------------------------------------------
# Compose & .env generation
# ---------------------------------------------------------------------------
build_allowed_origins() {
  local bind
  bind="$(strip_brackets "$1")"
  local port="$2"
  local origins="http://localhost:${port},http://127.0.0.1:${port}"
  if ! is_loopback "$bind" && [ "$bind" != "0.0.0.0" ] && [ "$bind" != "::" ]; then
    local hp
    hp="$(format_host_port "$bind" "$port")"
    origins="${origins},http://${hp}"
  fi
  printf '%s' "$origins"
}

write_config_files() {
  local mode="$1"          # "pull" or "build"
  local build_ctx="$2"     # path when mode == "build", empty otherwise
  local env_file="${INSTALL_DIR}/.env"
  local compose_file="${INSTALL_DIR}/compose.yml"

  mkdir -p "$INSTALL_DIR"
  chmod 700 "$INSTALL_DIR"

  local host_port port_mapping allowed_origins
  host_port="$(format_host_port "$BIND" "$PORT")"
  port_mapping="${host_port}:8000"
  allowed_origins="$(build_allowed_origins "$BIND" "$PORT")"

  # Write .env atomically with 0600 permissions so secrets are never world-readable.
  TMP_ENV="${env_file}.tmp.$$"
  (
    umask 077
    {
      printf '# Managed by AdTestPro install.sh\n'
      printf 'ADTESTPRO_INSTALL_MODE=%s\n' "$(encode_env_value "$mode")"
      printf 'ADTESTPRO_IMAGE=%s\n' "$(encode_env_value "$IMAGE")"
      printf 'ADTESTPRO_BIND=%s\n' "$(encode_env_value "$BIND")"
      printf 'ADTESTPRO_PORT=%s\n' "$(encode_env_value "$PORT")"
      printf 'ADTESTPRO_PORT_MAPPING=%s\n' "$(encode_env_value "$port_mapping")"
      printf 'ADTESTPRO_AUTH_TOKEN=%s\n' "$(encode_env_value "$AUTH_TOKEN")"
      printf 'ALLOWED_ORIGINS=%s\n' "$(encode_env_value "$allowed_origins")"
      if [ "$mode" = "build" ]; then
        printf 'ADTESTPRO_BUILD_CONTEXT=%s\n' "$(encode_env_value "$build_ctx")"
      fi
    } > "$TMP_ENV"
    chmod 600 "$TMP_ENV"
  )
  mv "$TMP_ENV" "$env_file"
  TMP_ENV=""

  # Write compose.yml (contains zero secrets; references .env variables).
  TMP_COMPOSE="${compose_file}.tmp.$$"
  if [ "$mode" = "build" ]; then
    cat > "$TMP_COMPOSE" <<EOF
# Managed by AdTestPro install.sh (mode: build).
# Re-run install.sh --update to rebuild and restart while preserving /data.
name: ${PROJECT_NAME}

services:
  web:
    container_name: ${CONTAINER_NAME}
    image: \${ADTESTPRO_IMAGE:-adtestpro:local}
    build:
      context: \${ADTESTPRO_BUILD_CONTEXT}
      dockerfile: Dockerfile
    ports:
      - "\${ADTESTPRO_PORT_MAPPING:-127.0.0.1:8000:8000}"
    volumes:
      - ${VOLUME_NAME}:/data
    environment:
      - PYTHONUNBUFFERED=1
      - ADTESTPRO_DATA_DIR=/data
      - ADTESTPRO_DISABLE_KEYRING=1
      - ADTESTPRO_AUTH_TOKEN=\${ADTESTPRO_AUTH_TOKEN:-}
      - ALLOWED_ORIGINS=\${ALLOWED_ORIGINS:-http://localhost:8000,http://127.0.0.1:8000}
    restart: unless-stopped
    networks:
      - ${NETWORK_NAME}

networks:
  ${NETWORK_NAME}:
    name: ${NETWORK_NAME}

volumes:
  ${VOLUME_NAME}:
    name: ${VOLUME_NAME}
EOF
  else
    cat > "$TMP_COMPOSE" <<EOF
# Managed by AdTestPro install.sh (mode: pull).
# Re-run install.sh --update to pull and restart while preserving /data.
name: ${PROJECT_NAME}

services:
  web:
    container_name: ${CONTAINER_NAME}
    image: \${ADTESTPRO_IMAGE:-${DEFAULT_IMAGE}}
    ports:
      - "\${ADTESTPRO_PORT_MAPPING:-127.0.0.1:8000:8000}"
    volumes:
      - ${VOLUME_NAME}:/data
    environment:
      - PYTHONUNBUFFERED=1
      - ADTESTPRO_DATA_DIR=/data
      - ADTESTPRO_DISABLE_KEYRING=1
      - ADTESTPRO_AUTH_TOKEN=\${ADTESTPRO_AUTH_TOKEN:-}
      - ALLOWED_ORIGINS=\${ALLOWED_ORIGINS:-http://localhost:8000,http://127.0.0.1:8000}
    restart: unless-stopped
    networks:
      - ${NETWORK_NAME}

networks:
  ${NETWORK_NAME}:
    name: ${NETWORK_NAME}

volumes:
  ${VOLUME_NAME}:
    name: ${VOLUME_NAME}
EOF
  fi
  chmod 644 "$TMP_COMPOSE"
  mv "$TMP_COMPOSE" "$compose_file"
  TMP_COMPOSE=""
}

run_compose() {
  if [ -f "${INSTALL_DIR}/.env" ]; then
    docker compose \
      -f "${INSTALL_DIR}/compose.yml" \
      --env-file "${INSTALL_DIR}/.env" \
      -p "$PROJECT_NAME" \
      "$@"
  else
    docker compose \
      -f "${INSTALL_DIR}/compose.yml" \
      -p "$PROJECT_NAME" \
      "$@"
  fi
}

# ---------------------------------------------------------------------------
# Health wait & summary output
# ---------------------------------------------------------------------------
health_probe_url() {
  local bind
  bind="$(strip_brackets "$1")"
  local port="$2"
  case "$bind" in
    0.0.0.0|127.0.0.1|localhost) printf 'http://127.0.0.1:%s/health' "$port" ;;
    ::|::1)                      printf 'http://[::1]:%s/health' "$port" ;;
    *:*)                         printf 'http://[%s]:%s/health' "$bind" "$port" ;;
    *)                           printf 'http://%s:%s/health' "$bind" "$port" ;;
  esac
}

probe_health() {
  local url="$1"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSg --connect-timeout 2 --max-time 3 "$url" >/dev/null 2>&1
    return $?
  fi
  if command -v wget >/dev/null 2>&1; then
    wget -qO- --timeout=3 "$url" >/dev/null 2>&1
    return $?
  fi
  docker exec "$CONTAINER_NAME" python -c \
    "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status==200 else 1)" \
    >/dev/null 2>&1
}

wait_for_health() {
  local url
  url="$(health_probe_url "$BIND" "$PORT")"
  info "Waiting for AdTestPro health check at ${url} (timeout: ${HEALTH_TIMEOUT}s)..."

  local elapsed=0
  local status=""
  while [ "$elapsed" -lt "$HEALTH_TIMEOUT" ]; do
    if probe_health "$url"; then
      info "AdTestPro is healthy!"
      return 0
    fi

    status="$(docker inspect --format '{{.State.Status}}' "$CONTAINER_NAME" 2>/dev/null || true)"
    if [ "$status" = "exited" ] || [ "$status" = "dead" ]; then
      err "Container '${CONTAINER_NAME}' exited unexpectedly (status: ${status}). Recent logs:"
      run_compose logs --tail=30 >&2 || true
      return 1
    fi

    sleep 1
    elapsed=$((elapsed + 1))
  done

  err "Timed out after ${HEALTH_TIMEOUT}s waiting for ${url}. Recent logs:"
  run_compose logs --tail=30 >&2 || true
  return 1
}

access_url() {
  local bind
  bind="$(strip_brackets "$1")"
  local port="$2"
  case "$bind" in
    0.0.0.0) printf 'http://127.0.0.1:%s' "$port" ;;
    ::)      printf 'http://[::1]:%s' "$port" ;;
    *:*)     printf 'http://[%s]:%s' "$bind" "$port" ;;
    *)       printf 'http://%s:%s' "$bind" "$port" ;;
  esac
}

print_summary() {
  local verb="$1" # "installed" or "updated"
  local url
  url="$(access_url "$BIND" "$PORT")"
  local bind_clean
  bind_clean="$(strip_brackets "$BIND")"

  printf '\n'
  printf '============================================================\n'
  printf '  AdTestPro %s and running\n' "$verb"
  printf '============================================================\n'
  printf '  URL:        %s\n' "$url"
  if [ "$bind_clean" = "0.0.0.0" ] || [ "$bind_clean" = "::" ]; then
    printf '  Network:    listening on %s:%s (also reachable via this host IP)\n' "$BIND" "$PORT"
  else
    printf '  Bind:       %s\n' "$(format_host_port "$BIND" "$PORT")"
  fi
  printf '  Config dir: %s\n' "$INSTALL_DIR"
  printf '  Data vol:   %s -> /data\n' "$VOLUME_NAME"

  if [ -n "$AUTH_TOKEN" ]; then
    printf '\n'
    if [ "$TOKEN_GENERATED" -eq 1 ]; then
      printf '  Auth token (auto-generated for non-localhost bind):\n'
      printf '    %s\n' "$AUTH_TOKEN"
      printf '  Saved in %s/.env (mode 0600).\n' "$INSTALL_DIR"
    else
      printf '  Auth:       enabled via ADTESTPRO_AUTH_TOKEN in %s/.env\n' "$INSTALL_DIR"
    fi
    printf '  Login:      Browser HTTP Basic (any username, password = token)\n'
    printf '              or API header: Authorization: Bearer <token>\n'
  fi

  printf '\n'
  printf '  Next step:\n'
  printf '    Open %s/settings to add your LLM provider API key\n' "$url"
  printf '    (OpenRouter, OpenAI, or local Ollama) and click "Test connection".\n'
  local dir_flag=""
  if [ "$INSTALL_DIR" != "${HOME}/.adtestpro" ]; then
    dir_flag=" --dir ${INSTALL_DIR}"
  fi

  printf '\n'
  printf '  Useful commands:\n'
  printf '    Logs:      docker compose -f %s/compose.yml logs -f\n' "$INSTALL_DIR"
  printf '    Update:    curl -fsSL https://adtest.pro/install.sh | bash -s -- --update%s\n' "$dir_flag"
  printf '    Uninstall: curl -fsSL https://adtest.pro/install.sh | bash -s -- --uninstall%s\n' "$dir_flag"
  printf '============================================================\n'
}

# ---------------------------------------------------------------------------
# Actions: install, update, uninstall
# ---------------------------------------------------------------------------
resolve_auth_token() {
  local existing_token="${1:-}"
  if [ "$TOKEN_SET" -eq 1 ]; then
    validate_token "$AUTH_TOKEN"
    if [ -n "$AUTH_TOKEN" ] && [ "${#AUTH_TOKEN}" -lt 16 ] && ! is_loopback "$BIND"; then
      warn "Provided --auth-token is shorter than 16 characters; consider using a stronger secret for non-localhost binds."
    fi
    return 0
  fi

  if [ -n "$existing_token" ]; then
    AUTH_TOKEN="$existing_token"
    return 0
  fi

  if ! is_loopback "$BIND"; then
    info "Binding beyond localhost (${BIND}) without an auth token; generating a 256-bit ADTESTPRO_AUTH_TOKEN..."
    AUTH_TOKEN="$(generate_token)"
    TOKEN_GENERATED=1
  else
    AUTH_TOKEN=""
  fi
}

do_install_or_update() {
  local is_update="$1" # 0 = install, 1 = update
  local env_file="${INSTALL_DIR}/.env"
  local compose_file="${INSTALL_DIR}/compose.yml"

  check_docker

  local existing_bind="" existing_port="" existing_token="" existing_image="" existing_mode="" existing_ctx=""
  if [ "$is_update" -eq 1 ]; then
    if [ ! -f "$compose_file" ]; then
      die "AdTestPro is not installed in '${INSTALL_DIR}' (${compose_file} not found). Run without --update to install."
    fi
    info "Updating AdTestPro installation in ${INSTALL_DIR}..."
  fi

  if [ -f "$env_file" ]; then
    existing_bind="$(read_env_value "$env_file" "ADTESTPRO_BIND")"
    existing_port="$(read_env_value "$env_file" "ADTESTPRO_PORT")"
    existing_token="$(read_env_value "$env_file" "ADTESTPRO_AUTH_TOKEN")"
    existing_image="$(read_env_value "$env_file" "ADTESTPRO_IMAGE")"
    existing_mode="$(read_env_value "$env_file" "ADTESTPRO_INSTALL_MODE")"
    existing_ctx="$(read_env_value "$env_file" "ADTESTPRO_BUILD_CONTEXT")"
  fi

  # Apply defaults or preserve existing settings on --update / re-install.
  if [ "$BIND_SET" -eq 0 ]; then
    BIND="${existing_bind:-${DEFAULT_BIND}}"
  fi
  if [ "$PORT_SET" -eq 0 ]; then
    PORT="${existing_port:-${DEFAULT_PORT}}"
  fi
  if [ "$BUILD_SET" -eq 0 ]; then
    if [ "$IMAGE_SET" -eq 1 ]; then
      # Explicitly passing --image / --tag switches back to pull mode.
      BUILD_MODE=0
    elif [ "$existing_mode" = "build" ]; then
      BUILD_MODE=1
    else
      BUILD_MODE=0
    fi
  fi
  if [ "$IMAGE_SET" -eq 0 ]; then
    if [ "$BUILD_MODE" -eq 1 ]; then
      IMAGE="${existing_image:-adtestpro:local}"
      # Switching from pull to --build should not reuse the GHCR ref as the local build tag unless explicit.
      if [ "$BUILD_SET" -eq 1 ] && [ "$existing_mode" != "build" ]; then
        IMAGE="adtestpro:local"
      fi
    else
      IMAGE="${existing_image:-${DEFAULT_IMAGE}}"
    fi
  fi

  BIND="$(strip_brackets "$BIND")"
  validate_bind "$BIND"
  # Docker Compose port mappings require a numeric IP (not the hostname "localhost").
  if [ "$BIND" = "localhost" ]; then
    BIND="127.0.0.1"
  fi
  validate_port "$PORT"
  validate_image "$IMAGE"
  check_container_ownership
  resolve_auth_token "$existing_token"

  if [ "$is_update" -eq 0 ] || [ "$PORT_SET" -eq 1 ] || [ "$BIND_SET" -eq 1 ]; then
    check_port_available "$BIND" "$PORT"
  fi

  local mode="pull"
  BUILD_CONTEXT=""
  if [ "$BUILD_MODE" -eq 1 ]; then
    mode="build"
    prepare_build_context "$existing_ctx"
  fi

  write_config_files "$mode" "$BUILD_CONTEXT"

  if [ "$mode" = "build" ]; then
    info "Building AdTestPro image (${IMAGE}) from ${BUILD_CONTEXT}..."
    run_compose build
  else
    info "Pulling ${IMAGE}..."
    if ! run_compose pull; then
      die "Failed to pull '${IMAGE}'. Check network access / image tag, or re-run with '--build' to build locally from source."
    fi
  fi

  info "Starting AdTestPro..."
  run_compose up -d --remove-orphans

  wait_for_health

  if [ "$is_update" -eq 1 ]; then
    print_summary "updated"
  else
    print_summary "installed"
  fi
}

confirm_data_deletion() {
  # Non-interactive safety: --yes alone never deletes /data unless --purge is also set.
  if [ "$ASSUME_YES" -eq 1 ]; then
    [ "$PURGE_DATA" -eq 1 ]
    return $?
  fi

  local reply=""
  local prompt="Delete persistent Docker volume '${VOLUME_NAME}' (API keys, settings, and run history)? [y/N] "
  if [ -t 0 ]; then
    printf '%s' "$prompt" >&2
    IFS= read -r reply || reply=""
  elif [ ! -f "${BASH_SOURCE[0]:-}" ] && [ -r /dev/tty ]; then
    # Script was piped via `curl ... | bash`: fd 0 is the script pipe, so read user input from /dev/tty.
    printf '%s' "$prompt" >/dev/tty
    IFS= read -r reply </dev/tty || reply=""
  elif [ -f "${BASH_SOURCE[0]:-}" ]; then
    # Executed from disk with redirected stdin (e.g. automated piping); EOF defaults safely to No.
    IFS= read -r reply || reply=""
  else
    warn "Non-interactive shell without TTY; preserving volume '${VOLUME_NAME}'. Pass '--uninstall --purge --yes' to delete /data non-interactively."
    return 1
  fi

  case "$reply" in
    y|Y|yes|YES|Yes) return 0 ;;
    *) return 1 ;;
  esac
}

do_uninstall() {
  check_docker

  local compose_file="${INSTALL_DIR}/compose.yml"
  local has_compose=0
  local has_container=0
  local has_volume=0

  [ -f "$compose_file" ] && has_compose=1
  if docker ps -a --filter "name=^/${CONTAINER_NAME}$" --format '{{.Names}}' 2>/dev/null | grep -qx "$CONTAINER_NAME"; then
    has_container=1
  fi
  if docker volume inspect "$VOLUME_NAME" >/dev/null 2>&1; then
    has_volume=1
  fi

  if [ "$has_compose" -eq 0 ] && [ "$has_container" -eq 0 ] && [ "$has_volume" -eq 0 ] && [ ! -d "$INSTALL_DIR" ]; then
    info "AdTestPro does not appear to be installed in ${INSTALL_DIR}. Nothing to remove."
    return 0
  fi

  if [ "$has_compose" -eq 1 ]; then
    info "Stopping and removing AdTestPro container and network..."
    run_compose down --remove-orphans
  elif [ "$has_container" -eq 1 ]; then
    info "Stopping and removing container '${CONTAINER_NAME}'..."
    docker rm -f "$CONTAINER_NAME" >/dev/null
  fi

  if [ "$has_volume" -eq 1 ]; then
    if confirm_data_deletion; then
      info "Removing persistent volume '${VOLUME_NAME}'..."
      docker volume rm "$VOLUME_NAME" >/dev/null
    else
      info "Preserved persistent volume '${VOLUME_NAME}' (settings & run history)."
      info "To delete it manually later: docker volume rm ${VOLUME_NAME}"
    fi
  fi

  if [ -d "$INSTALL_DIR" ]; then
    info "Removing install directory ${INSTALL_DIR}..."
    rm -rf "$INSTALL_DIR"
  fi

  info "AdTestPro uninstalled."
}

# ---------------------------------------------------------------------------
# Argument parsing & entrypoint
# ---------------------------------------------------------------------------
require_arg() {
  local flag="$1"
  local count="$2"
  if [ "$count" -lt 2 ]; then
    die "Option '${flag}' requires a value."
  fi
}

parse_args() {
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --update)
        [ "$ACTION" = "uninstall" ] && die "Cannot combine --update and --uninstall."
        ACTION="update"
        shift
        ;;
      --uninstall)
        [ "$ACTION" = "update" ] && die "Cannot combine --update and --uninstall."
        ACTION="uninstall"
        shift
        ;;
      --bind)
        require_arg "$1" "$#"
        BIND="$2"
        BIND_SET=1
        shift 2
        ;;
      --bind=*)
        BIND="${1#--bind=}"
        BIND_SET=1
        shift
        ;;
      --port)
        require_arg "$1" "$#"
        PORT="$2"
        PORT_SET=1
        shift 2
        ;;
      --port=*)
        PORT="${1#--port=}"
        PORT_SET=1
        shift
        ;;
      --auth-token)
        require_arg "$1" "$#"
        AUTH_TOKEN="$2"
        TOKEN_SET=1
        shift 2
        ;;
      --auth-token=*)
        AUTH_TOKEN="${1#--auth-token=}"
        TOKEN_SET=1
        shift
        ;;
      --dir)
        require_arg "$1" "$#"
        INSTALL_DIR="$2"
        shift 2
        ;;
      --dir=*)
        INSTALL_DIR="${1#--dir=}"
        shift
        ;;
      --image)
        require_arg "$1" "$#"
        IMAGE="$2"
        IMAGE_SET=1
        shift 2
        ;;
      --image=*)
        IMAGE="${1#--image=}"
        IMAGE_SET=1
        shift
        ;;
      --tag)
        require_arg "$1" "$#"
        [ -n "$2" ] || die "Option '--tag' requires a non-empty tag."
        IMAGE="ghcr.io/ananyap-wdw/adtestpro:${2}"
        IMAGE_SET=1
        shift 2
        ;;
      --tag=*)
        [ -n "${1#--tag=}" ] || die "Option '--tag' requires a non-empty tag."
        IMAGE="ghcr.io/ananyap-wdw/adtestpro:${1#--tag=}"
        IMAGE_SET=1
        shift
        ;;
      --build)
        BUILD_MODE=1
        BUILD_SET=1
        shift
        ;;
      --purge)
        PURGE_DATA=1
        shift
        ;;
      -y|--yes)
        ASSUME_YES=1
        shift
        ;;
      -h|--help)
        usage
        exit 0
        ;;
      *)
        die "Unknown option '$1'. Run with --help to see supported options."
        ;;
    esac
  done
}

main() {
  parse_args "$@"
  validate_install_dir "$INSTALL_DIR"
  validate_positive_int "ADTESTPRO_HEALTH_TIMEOUT" "$HEALTH_TIMEOUT"

  case "$ACTION" in
    install)   do_install_or_update 0 ;;
    update)    do_install_or_update 1 ;;
    uninstall) do_uninstall ;;
    *)         die "Unsupported action '${ACTION}'." ;;
  esac
}

main "$@"
