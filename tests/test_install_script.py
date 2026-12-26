"""Offline tests for scripts/install.sh (syntax, shellcheck, CLI, security, update, uninstall)."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INSTALL_SCRIPT = ROOT / "scripts" / "install.sh"


def _write_exec(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)


def _make_harness(
    tmp_path: Path,
    *,
    has_docker: bool = True,
    docker_compose_ok: bool = True,
    docker_info_ok: bool = True,
    pull_ok: bool = True,
    container_status: str = "running",
    container_project: str = "adtestpro",
    health_ok: bool = True,
    ss_listeners: str = "",
    initial_running_ports: str = "",
    initial_container_exists: bool = False,
    initial_volume_exists: bool = False,
    has_git: bool = True,
) -> tuple[Path, Path, dict[str, str]]:
    """Build an isolated fake PATH + HOME + state dir for running scripts/install.sh offline."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    home_dir = tmp_path / "home"
    home_dir.mkdir(parents=True, exist_ok=True)
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)

    if initial_running_ports:
        (state_dir / "container_ports").write_text(initial_running_ports, encoding="utf-8")
        (state_dir / "container_exists").write_text("1", encoding="utf-8")
    elif initial_container_exists:
        (state_dir / "container_exists").write_text("1", encoding="utf-8")
    if initial_volume_exists:
        (state_dir / "volume_exists").write_text("1", encoding="utf-8")

    # Fake docker CLI tracking invocations, container state, and volume lifecycle.
    if has_docker:
        _write_exec(
            bin_dir / "docker",
            f"""#!/usr/bin/env bash
set -euo pipefail
STATE="{state_dir}"
printf '%s\\n' "$*" >> "$STATE/docker.log"

if [ "${{1:-}}" = "compose" ]; then
  shift
  if [ "${{1:-}}" = "version" ]; then
    exit {0 if docker_compose_ok else 1}
  fi
  # Parse past compose flags (-f, --env-file, -p) to reach subcommand.
  while [ "$#" -gt 0 ]; do
    case "$1" in
      -f|--env-file|-p) shift 2 ;;
      *) break ;;
    esac
  done
  sub="${{1:-}}"
  case "$sub" in
    pull)
      exit {0 if pull_ok else 1}
      ;;
    build)
      exit 0
      ;;
    up)
      printf '1\\n' > "$STATE/container_exists"
      printf '1\\n' > "$STATE/volume_exists"
      printf '127.0.0.1:8000->8000/tcp\\n' > "$STATE/container_ports"
      exit 0
      ;;
    down)
      rm -f "$STATE/container_exists" "$STATE/container_ports"
      exit 0
      ;;
    logs)
      printf 'adtestpro-fake-log: startup failed\\n'
      exit 0
      ;;
    *)
      exit 0
      ;;
  esac
fi

case "${{1:-}}" in
  info)
    exit {0 if docker_info_ok else 1}
    ;;
  ps)
    if [ -f "$STATE/container_exists" ]; then
      if printf '%s' "$*" | grep -q '{{{{.Ports}}}}'; then
        cat "$STATE/container_ports" 2>/dev/null || true
      else
        printf 'adtestpro\\n'
      fi
    fi
    exit 0
    ;;
  inspect)
    if printf '%s' "$*" | grep -q 'com.docker.compose.project'; then
      printf '{container_project}\\n'
    else
      printf '{container_status}\\n'
    fi
    exit 0
    ;;
  rm)
    rm -f "$STATE/container_exists" "$STATE/container_ports"
    exit 0
    ;;
  volume)
    case "${{2:-}}" in
      inspect)
        [ -f "$STATE/volume_exists" ] && exit 0 || exit 1
        ;;
      rm)
        rm -f "$STATE/volume_exists"
        exit 0
        ;;
    esac
    exit 0
    ;;
  exec)
    exit {0 if health_ok else 1}
    ;;
  *)
    exit 0
    ;;
esac
""",
        )

    # Fake curl for /health polling.
    _write_exec(
        bin_dir / "curl",
        f"""#!/usr/bin/env bash
printf '%s\\n' "$*" >> "{state_dir}/curl.log"
if [ "{1 if health_ok else 0}" = "1" ]; then
  printf '{{"status":"healthy"}}\\n'
  exit 0
fi
exit 7
""",
    )

    # Fake ss so port checks are deterministic regardless of host OS / running services.
    _write_exec(
        bin_dir / "ss",
        f"""#!/usr/bin/env bash
cat <<'EOF'
{ss_listeners}
EOF
""",
    )

    # Fake lsof (returns header only so ss/lsof never sees real host processes).
    _write_exec(
        bin_dir / "lsof",
        """#!/usr/bin/env bash
exit 1
""",
    )

    # Fake git for --build clone/pull tests.
    if has_git:
        _write_exec(
            bin_dir / "git",
            f"""#!/usr/bin/env bash
set -euo pipefail
printf '%s\\n' "$*" >> "{state_dir}/git.log"
if [ "${{1:-}}" = "clone" ]; then
  dest="${{@: -1}}"
  mkdir -p "$dest/app" "$dest/.git"
  printf 'FROM python:3.11-slim\\n' > "$dest/Dockerfile"
  printf 'app = object()\\n' > "$dest/app/main.py"
fi
exit 0
""",
        )

    # Keep standard POSIX tools on PATH while ensuring our shims win (and hiding real docker/git when disabled).
    safe_path = [str(bin_dir)]
    for tool in (
        "bash", "cat", "awk", "grep", "sed", "tr", "wc", "head", "od",
        "chmod", "mkdir", "mv", "rm", "sleep", "uname", "dirname", "openssl", "python3",
    ):
        found = shutil.which(tool)
        if found:
            link = bin_dir / tool
            if not link.exists():
                link.symlink_to(found)
    env = {
        "PATH": ":".join(safe_path),
        "HOME": str(home_dir),
        "ADTESTPRO_HEALTH_TIMEOUT": "3",
    }
    return home_dir, state_dir, env


def _run_installer(
    args: list[str],
    env: dict[str, str],
    *,
    cwd: Path | None = None,
    stdin_text: str | None = None,
    piped: bool = False,
) -> subprocess.CompletedProcess[str]:
    if piped:
        script_bytes = INSTALL_SCRIPT.read_text(encoding="utf-8")
        return subprocess.run(
            ["bash", "-s", "--", *args],
            input=script_bytes,
            text=True,
            capture_output=True,
            env=env,
            cwd=cwd or Path(env["HOME"]),
            timeout=20,
        )
    return subprocess.run(
        ["bash", str(INSTALL_SCRIPT), *args],
        input=stdin_text if stdin_text is not None else "",
        text=True,
        capture_output=True,
        env=env,
        cwd=cwd or Path(env["HOME"]),
        timeout=20,
    )


def test_install_script_syntax_executable_and_shellcheck():
    assert INSTALL_SCRIPT.exists(), "scripts/install.sh must exist"
    mode = INSTALL_SCRIPT.stat().st_mode
    assert mode & stat.S_IXUSR, "scripts/install.sh must be executable"

    # Syntax check under bash
    syntax = subprocess.run(["bash", "-n", str(INSTALL_SCRIPT)], capture_output=True, text=True)
    assert syntax.returncode == 0, syntax.stderr

    # ShellCheck gate when installed (always installed in CI and dev)
    shellcheck = shutil.which("shellcheck")
    if shellcheck:
        sc = subprocess.run([shellcheck, "-s", "bash", str(INSTALL_SCRIPT)], capture_output=True, text=True)
        assert sc.returncode == 0, f"shellcheck failed:\n{sc.stdout}\n{sc.stderr}"


def test_help_prints_usage_and_exits_zero(tmp_path):
    _, _, env = _make_harness(tmp_path, has_docker=False)
    res = _run_installer(["--help"], env)
    assert res.returncode == 0
    assert "AdTestPro Self-Host Installer" in res.stdout
    assert "--update" in res.stdout
    assert "--uninstall" in res.stdout
    assert "--bind" in res.stdout
    assert "--auth-token" in res.stdout


def test_prerequisite_failures_are_clear(tmp_path):
    # Missing docker
    _, _, env = _make_harness(tmp_path / "no_docker", has_docker=False)
    res = _run_installer([], env)
    assert res.returncode != 0
    assert "Docker is not installed" in res.stderr

    # Missing docker compose v2
    _, _, env = _make_harness(tmp_path / "no_compose", docker_compose_ok=False)
    res = _run_installer([], env)
    assert res.returncode != 0
    assert "Docker Compose v2" in res.stderr

    # Stopped docker daemon
    _, _, env = _make_harness(tmp_path / "no_daemon", docker_info_ok=False)
    res = _run_installer([], env)
    assert res.returncode != 0
    assert "Cannot connect to the Docker daemon" in res.stderr


def test_port_in_use_fails_unless_owned_by_adtestpro(tmp_path):
    ss_busy = "LISTEN 0 128 127.0.0.1:8000 0.0.0.0:*"
    _, _, env = _make_harness(tmp_path, ss_listeners=ss_busy)
    res = _run_installer([], env)
    assert res.returncode != 0
    assert "Port 8000 is already in use" in res.stderr

    # When our own adtestpro container holds port 8000, re-install is idempotent.
    _, _, env_own = _make_harness(
        tmp_path / "own",
        ss_listeners=ss_busy,
        initial_running_ports="127.0.0.1:8000->8000/tcp",
    )
    res_own = _run_installer([], env_own)
    assert res_own.returncode == 0, res_own.stderr


def test_default_install_loopback_ghcr_and_health_wait(tmp_path):
    home, state, env = _make_harness(tmp_path)
    res = _run_installer([], env, piped=True)
    assert res.returncode == 0, f"stdout={res.stdout}\nstderr={res.stderr}"

    install_dir = home / ".adtestpro"
    compose_yml = (install_dir / "compose.yml").read_text(encoding="utf-8")
    env_file = install_dir / ".env"
    env_text = env_file.read_text(encoding="utf-8")

    # Permissions: directory 0700, .env 0600
    assert stat.S_IMODE(install_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(env_file.stat().st_mode) == 0o600

    # Loopback default, GHCR image, persistent adtestpro-data volume, no forced auth token
    assert "ghcr.io/ananyap-wdw/adtestpro:latest" in compose_yml
    assert "adtestpro-data:/data" in compose_yml
    assert "ADTESTPRO_PORT_MAPPING=127.0.0.1:8000:8000" in env_text
    assert "ADTESTPRO_AUTH_TOKEN=\n" in env_text

    # Docker pull + up invoked, /health polled, summary printed with /settings next step
    docker_log = (state / "docker.log").read_text(encoding="utf-8")
    assert " pull" in docker_log
    assert " up -d --remove-orphans" in docker_log
    curl_log = (state / "curl.log").read_text(encoding="utf-8")
    assert "http://127.0.0.1:8000/health" in curl_log
    assert "http://127.0.0.1:8000/settings" in res.stdout


def test_non_localhost_bind_autogenerates_strong_token(tmp_path):
    home, state, env = _make_harness(tmp_path)
    res = _run_installer(["--bind", "0.0.0.0", "--port", "8080"], env)
    assert res.returncode == 0, res.stderr

    env_text = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")
    m = re.search(r"^ADTESTPRO_AUTH_TOKEN=([0-9a-f]{64})$", env_text, re.MULTILINE)
    assert m, f"Expected 64-hex-char auto-generated token in .env:\n{env_text}"
    token = m.group(1)

    assert "ADTESTPRO_PORT_MAPPING=0.0.0.0:8080:8000" in env_text
    assert "ALLOWED_ORIGINS=http://localhost:8080,http://127.0.0.1:8080" in env_text
    assert token in res.stdout
    assert "Authorization: Bearer" in res.stdout

    # Health check probes 127.0.0.1 even when bound to 0.0.0.0
    curl_log = (state / "curl.log").read_text(encoding="utf-8")
    assert "http://127.0.0.1:8080/health" in curl_log


def test_ipv6_loopback_and_wildcard_binds(tmp_path):
    # ::1 is loopback -> no auto-generated token, bracketed port mapping
    home1, state1, env1 = _make_harness(tmp_path / "v6lo")
    res1 = _run_installer(["--bind", "::1", "--port", "8001"], env1)
    assert res1.returncode == 0, res1.stderr
    env1_text = (home1 / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert "ADTESTPRO_PORT_MAPPING=[::1]:8001:8000" in env1_text
    assert "ADTESTPRO_AUTH_TOKEN=\n" in env1_text
    assert "http://[::1]:8001/health" in (state1 / "curl.log").read_text(encoding="utf-8")

    # :: is non-loopback -> auto-generates token, bracketed port mapping
    home2, _, env2 = _make_harness(tmp_path / "v6all")
    res2 = _run_installer(["--bind", "::", "--port", "8002"], env2)
    assert res2.returncode == 0, res2.stderr
    env2_text = (home2 / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert "ADTESTPRO_PORT_MAPPING=[::]:8002:8000" in env2_text
    assert re.search(r"^ADTESTPRO_AUTH_TOKEN=[0-9a-f]{64}$", env2_text, re.MULTILINE)


def test_special_character_auth_token_roundtrips_safely_on_update(tmp_path):
    home, _, env = _make_harness(tmp_path)
    secret = "my$tricky!tok#with spaces"
    res = _run_installer(["--bind", "0.0.0.0", "--auth-token", secret], env)
    assert res.returncode == 0, res.stderr

    # .env must quote safely without executing or expanding $tricky
    env_text = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert f"ADTESTPRO_AUTH_TOKEN='{secret}'" in env_text

    # Running --update preserves the exact token intact
    res_up = _run_installer(["--update"], env)
    assert res_up.returncode == 0, res_up.stderr
    env_text2 = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert f"ADTESTPRO_AUTH_TOKEN='{secret}'" in env_text2

    # Also test a token containing a single quote + $ + " (double-quoted .env branch)
    home2, _, env2 = _make_harness(tmp_path / "dq")
    secret2 = """tok'with$and"quote"""
    res2 = _run_installer(["--bind", "0.0.0.0", "--auth-token", secret2], env2)
    assert res2.returncode == 0, res2.stderr
    env2_before = (home2 / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert _run_installer(["--update"], env2).returncode == 0
    assert (home2 / ".adtestpro" / ".env").read_text(encoding="utf-8") == env2_before


def test_input_validation_rejects_bad_flags_and_unsafe_dir(tmp_path):
    home, _, env = _make_harness(tmp_path)
    for bad_args in (
        ["--port", "0"],
        ["--port", "70000"],
        ["--port", "abc"],
        ["--bind", "127.0.0.999"],
        ["--bind", "1.2.3.4;rm"],
        ["--dir", "/"],
        ["--dir", str(home)],
        ["--auth-token", ""],
        ["--tag", ""],
        ["--tag="],
        ["--image", "ghcr.io/ananyap-wdw/adtestpro:"],
        ["--update", "--uninstall"],
        ["--unknown-flag"],
    ):
        res = _run_installer(bad_args, env)
        assert res.returncode != 0, f"Expected failure for {bad_args}, got 0"


def test_ghcr_pull_failure_guides_user_to_build_fallback(tmp_path):
    _, _, env = _make_harness(tmp_path, pull_ok=False)
    res = _run_installer([], env)
    assert res.returncode != 0
    assert "--build" in res.stderr


def test_build_fallback_clones_and_builds_when_outside_repo(tmp_path):
    home, state, env = _make_harness(tmp_path)
    # Run from $HOME (not inside repo), piped so script dir isn't detected as repo
    res = _run_installer(["--build"], env, cwd=home, piped=True)
    assert res.returncode == 0, res.stderr

    compose_yml = (home / ".adtestpro" / "compose.yml").read_text(encoding="utf-8")
    env_text = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert "build:" in compose_yml
    assert "ADTESTPRO_INSTALL_MODE=build" in env_text
    assert f"ADTESTPRO_BUILD_CONTEXT={home / '.adtestpro' / 'src'}" in env_text
    assert "clone --depth 1" in (state / "git.log").read_text(encoding="utf-8")
    assert " build" in (state / "docker.log").read_text(encoding="utf-8")

    # --update in build mode pulls git + rebuilds without needing --build again
    res_up = _run_installer(["--update"], env, cwd=home, piped=True)
    assert res_up.returncode == 0, res_up.stderr
    assert "pull --ff-only" in (state / "git.log").read_text(encoding="utf-8")


def test_build_fallback_uses_local_repo_checkout_when_available(tmp_path):
    home, state, env = _make_harness(tmp_path)
    res = _run_installer(["--build"], env, cwd=ROOT)
    assert res.returncode == 0, res.stderr
    env_text = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert f"ADTESTPRO_BUILD_CONTEXT={ROOT}" in env_text
    assert not (state / "git.log").exists()


def test_health_check_fails_fast_when_container_exits(tmp_path):
    _, _, env = _make_harness(tmp_path, health_ok=False, container_status="exited")
    res = _run_installer([], env)
    assert res.returncode != 0
    assert "exited unexpectedly" in res.stderr
    assert "adtestpro-fake-log: startup failed" in res.stderr


def test_update_requires_existing_install_and_is_idempotent(tmp_path):
    home, _, env = _make_harness(tmp_path)
    # Before install, --update fails clearly
    res_missing = _run_installer(["--update"], env)
    assert res_missing.returncode != 0
    assert "not installed" in res_missing.stderr

    # Install with custom bind/port, then run --update twice
    assert _run_installer(["--bind", "0.0.0.0", "--port", "9001"], env).returncode == 0
    env_before = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")

    for _ in range(2):
        res_up = _run_installer(["--update"], env)
        assert res_up.returncode == 0, res_up.stderr
        assert "AdTestPro updated and running" in res_up.stdout

    env_after = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert env_after == env_before


def test_uninstall_requires_confirmation_before_deleting_data(tmp_path):
    # Case 1: decline confirmation ("n") -> container removed, volume preserved
    home1, state1, env1 = _make_harness(tmp_path / "u1")
    assert _run_installer([], env1).returncode == 0
    assert (state1 / "volume_exists").exists()

    res1 = _run_installer(["--uninstall"], env1, stdin_text="n\n")
    assert res1.returncode == 0, res1.stderr
    assert not (state1 / "container_exists").exists()
    assert (state1 / "volume_exists").exists()
    assert "Preserved persistent volume 'adtestpro-data'" in res1.stdout
    assert not (home1 / ".adtestpro").exists()

    # Case 2: --yes WITHOUT --purge still preserves volume (safe non-interactive default)
    _, state2, env2 = _make_harness(tmp_path / "u2")
    assert _run_installer([], env2).returncode == 0
    res2 = _run_installer(["--uninstall", "--yes"], env2)
    assert res2.returncode == 0, res2.stderr
    assert (state2 / "volume_exists").exists()

    # Case 3: explicit confirmation ("y") deletes volume
    _, state3, env3 = _make_harness(tmp_path / "u3")
    assert _run_installer([], env3).returncode == 0
    res3 = _run_installer(["--uninstall"], env3, stdin_text="y\n")
    assert res3.returncode == 0, res3.stderr
    assert not (state3 / "volume_exists").exists()

    # Case 4: --purge --yes non-interactively deletes volume, and repeat --uninstall is idempotent
    _, state4, env4 = _make_harness(tmp_path / "u4")
    assert _run_installer([], env4).returncode == 0
    res4 = _run_installer(["--uninstall", "--purge", "--yes"], env4)
    assert res4.returncode == 0, res4.stderr
    assert not (state4 / "volume_exists").exists()

    res4_again = _run_installer(["--uninstall", "--yes"], env4)
    assert res4_again.returncode == 0
    assert "Nothing to remove" in res4_again.stdout


def test_docs_reference_one_line_installer():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    quickstart = (ROOT / "docs" / "getting-started" / "quickstart.md").read_text(encoding="utf-8")
    for name, content in (("README.md", readme), ("docs/getting-started/quickstart.md", quickstart)):
        assert "curl -fsSL https://adtest.pro/install.sh | bash" in content, f"Missing one-liner in {name}"
        assert "scripts/install.sh" in content, f"Missing scripts/install.sh link in {name}"


def test_bind_localhost_normalizes_to_loopback_ip_for_docker(tmp_path):
    home, _, env = _make_harness(tmp_path)
    res = _run_installer(["--bind", "localhost", "--port", "8015"], env)
    assert res.returncode == 0, res.stderr
    env_text = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")
    # Docker Engine rejects hostnames in `ports:`; localhost must become 127.0.0.1.
    assert "ADTESTPRO_BIND=127.0.0.1" in env_text
    assert "ADTESTPRO_PORT_MAPPING=127.0.0.1:8015:8000" in env_text
    assert "ADTESTPRO_AUTH_TOKEN=\n" in env_text


def test_switching_from_build_back_to_tag_switches_to_pull_mode(tmp_path):
    home, state, env = _make_harness(tmp_path)
    assert _run_installer(["--build"], env, cwd=ROOT).returncode == 0
    assert "ADTESTPRO_INSTALL_MODE=build" in (home / ".adtestpro" / ".env").read_text(encoding="utf-8")

    # Explicitly passing --tag switches back to pull mode instead of staying in build mode
    res = _run_installer(["--tag", "v2.0.1"], env, cwd=ROOT)
    assert res.returncode == 0, res.stderr
    env_text = (home / ".adtestpro" / ".env").read_text(encoding="utf-8")
    assert "ADTESTPRO_INSTALL_MODE=pull" in env_text
    assert "ADTESTPRO_IMAGE=ghcr.io/ananyap-wdw/adtestpro:v2.0.1" in env_text
    assert " pull" in (state / "docker.log").read_text(encoding="utf-8")


def test_uninstall_succeeds_even_when_env_file_is_missing(tmp_path):
    home, state, env = _make_harness(tmp_path)
    assert _run_installer([], env).returncode == 0
    (home / ".adtestpro" / ".env").unlink()

    res = _run_installer(["--uninstall", "--yes"], env)
    assert res.returncode == 0, res.stderr
    assert not (state / "container_exists").exists()
    assert not (home / ".adtestpro").exists()


def test_foreign_adtestpro_container_fails_fast_with_clear_remediation(tmp_path):
    _, _, env = _make_harness(
        tmp_path,
        initial_container_exists=True,
        container_project="",
    )
    res = _run_installer([], env)
    assert res.returncode != 0
    assert "not managed by this installer" in res.stderr
    assert "docker rm -f adtestpro" in res.stderr


def test_custom_dir_is_included_in_summary_commands(tmp_path):
    custom_dir = tmp_path / "opt-adtestpro"
    _, _, env = _make_harness(tmp_path)
    res = _run_installer(["--dir", str(custom_dir)], env)
    assert res.returncode == 0, res.stderr
    assert f"--update --dir {custom_dir}" in res.stdout
    assert f"--uninstall --dir {custom_dir}" in res.stdout
