#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# These directories and the eventual Studio process are isolated to this check.
work=$(mktemp -d "${TMPDIR:-/tmp}/studio-real-resume.XXXXXX")
mkdir -p "$work/bin" "$work/home"
pidfile="$work/studio.pid"
realpython=$(command -v python)
export DOT_REAL_PYTHON="$realpython" DOT_PROBE_PIDFILE="$pidfile"
cat > "$work/bin/python" <<'WRAP'
#!/usr/bin/env bash
if [[ "${1-}" == "-m" && "${2-}" == "adventure_studio.studio_gradio" ]]; then
  printf '%s\n' "$$" >> "$DOT_PROBE_PIDFILE"
fi
exec "$DOT_REAL_PYTHON" "$@"
WRAP
chmod +x "$work/bin/python"
unset ALL_PROXY all_proxy HTTP_PROXY HTTPS_PROXY http_proxy https_proxy
export HOME="$work/home" TMPDIR="$work" PATH="$work/bin:$PATH" CODESPACES=true
export PYTHONPATH="src${PYTHONPATH:+:$PYTHONPATH}" GRADIO_ANALYTICS_ENABLED=false PYTHONDONTWRITEBYTECODE=1
cleanup() {
  if [[ -f "$pidfile" ]]; then
    while IFS= read -r pid; do
      if [[ "$pid" =~ ^[0-9]+$ ]] && [[ -r "/proc/$pid/cmdline" ]] &&
         tr '\0' ' ' < "/proc/$pid/cmdline" | grep -Fq -- '-m adventure_studio.studio_gradio '; then
        kill "$pid" 2>/dev/null || true
      fi
    done < "$pidfile"
  fi
}
trap cleanup EXIT
if curl -sS --max-time 1 http://127.0.0.1:7860/config >/dev/null 2>&1; then
  echo "isolated test cannot run: port in use"; exit 1
fi
bash .devcontainer/start-studio.sh > "$work/first"
for n in $(seq 1 50); do
  if curl -fsS --max-time 1 http://127.0.0.1:7860/config -o "$work/config.json" 2>/dev/null; then break; fi
  sleep .5
done
bash .devcontainer/start-studio.sh > "$work/second"
python - "$work" <<'PY'
import json, os, sys
from pathlib import Path
w=Path(sys.argv[1])
config=json.loads((w/'config.json').read_text())
assert config['title']=='Adventure Studio'
ids={c.get('props',{}).get('elem_id') for c in config['components']}
assert {'studio-project-file','native-action-target','native-game-export-button'} <= ids
assert 'starting on port 7860' in (w/'first').read_text()
assert 'already listens on port 7860' in (w/'second').read_text()
pid,=(w/'studio.pid').read_text().splitlines()
os.kill(int(pid),0)
print('real Studio config reached; one launch; resume recognized same live process')
PY
