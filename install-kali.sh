#!/usr/bin/env bash
# One-command installer for the CAI security-baseline-audit branch on Kali Linux.
# Run from the downloaded repository root: bash ./install-kali.sh

set -Eeuo pipefail
IFS=$'\n\t'

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

log()  { printf '\n[CAI installer] %s\n' "$*"; }
warn() { printf '\n[CAI installer] WARNING: %s\n' "$*" >&2; }
die()  { printf '\n[CAI installer] ERROR: %s\n' "$*" >&2; exit 1; }

trap 'rc=$?; printf "\n[CAI installer] Failed at line %s (exit %s).\n" "$LINENO" "$rc" >&2; exit "$rc"' ERR

for required in pyproject.toml uv.lock .env.example src/cai; do
    [[ -e "$required" ]] || die "Run this script from the root of the downloaded CAI repository. Missing: $required"
done

[[ -f /etc/os-release ]] || die "Cannot identify this Linux distribution."
# shellcheck disable=SC1091
. /etc/os-release
case "${ID:-}" in
    kali|debian|ubuntu) ;;
    *) die "This installer supports Kali Linux and Debian/Ubuntu derivatives. Detected: ${PRETTY_NAME:-unknown}" ;;
esac

if [[ $EUID -eq 0 ]]; then
    SUDO=()
else
    command -v sudo >/dev/null 2>&1 || die "sudo is required. Install sudo or run this script as root."
    SUDO=(sudo)
fi

log "Installing system prerequisites."
"${SUDO[@]}" apt-get update
"${SUDO[@]}" apt-get install -y --no-install-recommends \
    ca-certificates curl git python3 \
    build-essential pkg-config \
    libjpeg-dev zlib1g-dev \
    libfreetype6-dev liblcms2-dev \
    libopenjp2-7-dev libtiff-dev \
    libwebp-dev libharfbuzz-dev \
    libfribidi-dev libxcb1-dev

if ! command -v uv >/dev/null 2>&1; then
    log "Installing uv."
    UV_INSTALL_DIR="${UV_INSTALL_DIR:-$HOME/.local/bin}"
    export UV_INSTALL_DIR
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$UV_INSTALL_DIR:$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
command -v uv >/dev/null 2>&1 || die "uv installation completed, but uv is not on PATH."

log "Installing Python 3.12."
uv python install 3.12

log "Installing CAI and all optional feature dependencies from uv.lock."
uv sync --locked --python 3.12 --all-extras

log "Verifying installed dependencies."
uv pip check --python .venv/bin/python
uv run --no-sync python -c 'import importlib.metadata as m; print("Installed cai-framework:", m.version("cai-framework"))'

if [[ ! -f .env ]]; then
    printf '\n'
    log "Creating an open-source-mode .env file."
    printf '%s\n' "The default provider is OpenAI-compatible. You can change provider settings in .env later."
    if [[ -t 0 ]]; then
        read -r -p "Model name [gpt-4o-mini]: " MODEL_NAME
        MODEL_NAME="${MODEL_NAME:-gpt-4o-mini}"
        read -r -s -p "OpenAI API key (press Enter to configure later): " OPENAI_KEY
        printf '\n'
    else
        MODEL_NAME="gpt-4o-mini"
        OPENAI_KEY=""
        warn "No interactive terminal. Created .env with a blank API key; edit it before using CAI."
    fi

    CAI_MODEL_VALUE="$MODEL_NAME" OPENAI_API_KEY_VALUE="$OPENAI_KEY" python3 - <<'PY'
import os
from pathlib import Path

def dotenv_quote(value: str) -> str:
    value = value.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "")
    return f'"{value}"'

content = "\n".join([
    "# Created by install-kali.sh. Keep private; do not commit this file.",
    "CAI_LICENSE_OFF=1",
    "CAI_SKIP_UPDATE_CHECK=1",
    "CAI_GUARDRAILS=true",
    "CAI_FETCH_ALLOW_INTERNAL=false",
    f"CAI_MODEL={dotenv_quote(os.environ['CAI_MODEL_VALUE'])}",
    f"OPENAI_API_KEY={dotenv_quote(os.environ['OPENAI_API_KEY_VALUE'])}",
    'ANTHROPIC_API_KEY=""',
    'OPENROUTER_API_KEY=""',
    'OLLAMA=""',
    "PROMPT_TOOLKIT_NO_CPR=1",
    "CAI_STREAM=false",
    "",
])
Path(".env").write_text(content, encoding="utf-8")
PY
    chmod 600 .env
else
    log "Existing .env found; leaving it unchanged."
    chmod 600 .env || true
fi

log "Installation and dependency checks completed."
printf '\nRepository: %s\nPython environment: %s/.venv\nConfiguration: %s/.env\n' "$SCRIPT_DIR" "$SCRIPT_DIR" "$SCRIPT_DIR"
printf '\nStart CAI:\n  uv run cai\n\nStart the terminal UI:\n  uv run cai --tui\n\n'
printf '%s\n' "Open-source mode is enabled. Alias-hosted models require separate Alias credentials."
printf '%s\n' "For Anthropic, OpenRouter, Ollama, or another provider, update the settings in .env."
printf '%s\n' "Use only in an isolated lab and against systems you are authorized to test."

if [[ -t 0 ]]; then
    read -r -p "Launch CAI now? [y/N]: " LAUNCH_NOW
    if [[ "$LAUNCH_NOW" =~ ^[Yy]$ ]]; then
        exec uv run cai
    fi
fi
