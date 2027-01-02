#!/usr/bin/env bash
set -euo pipefail

# Execute beside the wheel in the extracted distribution, never a developer checkout.
cd "$(dirname "${BASH_SOURCE[0]}")"
root="$PWD"
if [[ "$(uname -s):$(uname -m)" == Darwin:arm64 && -x /opt/homebrew/bin/brew ]]; then
  export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:$PATH"
fi
command -v python3.12 >/dev/null || { echo 'Bitte Python 3.12 installieren (auf dem Mac z. B. brew install python@3.12).' >&2; exit 1; }
shopt -s nullglob
wheels=(adventure_studio-*.whl)
if (( ${#wheels[@]} != 1 )) || [[ ! -f SHA256SUMS || ! -f .devcontainer/install-scummc.sh ]]; then
  echo 'Bitte das vollständige Studio-Archiv in einen eigenen Ordner entpacken.' >&2
  exit 1
fi
# Verify only the distributable Studio inputs, not editable game files.
wheel_sha=$(python3.12 - "${wheels[0]}" <<'PY'
import hashlib, sys
from pathlib import Path
root = Path.cwd()
for row in Path('SHA256SUMS').read_text().splitlines():
    wanted, name = row.split(maxsplit=1)
    path = (root / name).resolve()
    if not path.is_relative_to(root) or hashlib.sha256(path.read_bytes()).hexdigest() != wanted:
        raise SystemExit(f"Datei fehlt oder Prüfsumme falsch: {name}")
print(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())
PY
)
venv="$root/.studio-venv"
marker="$venv/.adventure-studio-wheel"
if [[ -e "$venv" || -L "$venv" ]]; then
  if [[ ! -f "$marker" ]] || [[ "$(cat "$marker")" != "$wheel_sha" ]]; then
    echo 'Vorhandene unbekannte Studio-Umgebung. Bitte das neue Archiv in einen frischen Ordner entpacken.' >&2
    exit 1
  fi
else
  python3.12 -m venv "$venv"
  printf '%s\n' "$wheel_sha" > "$marker"
fi
export PATH="$venv/bin:$PATH"
unset PYTHONPATH CODESPACES
if [[ ! -f "$venv/.adventure-studio-installed" ]]; then
  python -m pip install "$root/${wheels[0]}[studio]"
  python -m pip check
  touch "$venv/.adventure-studio-installed"
fi
bash .devcontainer/install-scummc.sh
export ADVENTURE_STUDIO_SCUMMC="$HOME/.cache/adventure-studio/scummc-v6-walkbox-cost-abi2"
export GRADIO_ANALYTICS_ENABLED=False
# The private Gradio server must reach its own loopback address even when
# the parent shell/OS uses a proxy. Preserve both pre-existing exception
# lists and do not alter the external proxy or enable a shareable link.
loopback_no_proxy="127.0.0.1,localhost,::1${NO_PROXY:+,$NO_PROXY}${no_proxy:+,$no_proxy}"
export NO_PROXY="$loopback_no_proxy" no_proxy="$loopback_no_proxy"
echo 'Studio startet lokal: http://127.0.0.1:7860 (Terminal zum Beenden geöffnet lassen).'
exec python -m adventure_studio.studio_gradio
