#!/usr/bin/env bash
set -euo pipefail

# On resume, distinguish our own Studio from an unrelated HTTP server.
# Do not terminate an existing process or claim a successful launch for it.
if python - <<'PYTHON'
import http.client
import json
import socket

host, port = "127.0.0.1", 7860
try:
    with socket.create_connection((host, port), timeout=1):
        pass
except ConnectionRefusedError:
    raise SystemExit(1)
except OSError:
    raise SystemExit(2)

conn = http.client.HTTPConnection(host, port, timeout=2)
try:
    conn.request("GET", "/config")
    response = conn.getresponse()
    config = json.load(response) if response.status == 200 else {}
    studio = config.get("title") == "Adventure Studio" and any(
        item.get("props", {}).get("elem_id") == "studio-project-file"
        for item in config.get("components", ())
    )
except (OSError, http.client.HTTPException, ValueError, TypeError, AttributeError):
    studio = False
finally:
    conn.close()
raise SystemExit(0 if studio else 2)
PYTHON
then
  echo "Adventure Studio already listens on port 7860"
  exit 0
else
  probe_status=$?
  if [[ "$probe_status" != 1 ]]; then
    echo "Port 7860 is in use, but Adventure Studio is not responding there. If it is still starting, try again shortly; otherwise free the port and restart." >&2
    exit 1
  fi
fi

STUDIO_LOG_DIR="${TMPDIR:-/tmp}/adventure-studio"
mkdir -p "$STUDIO_LOG_DIR"
ADVENTURE_STUDIO_SCUMMC="${HOME}/.cache/adventure-studio/scummc-v6-walkbox-abi1" \
  nohup python -m adventure_studio.studio_gradio > "$STUDIO_LOG_DIR/gradio.log" 2>&1 < /dev/null &
echo "Adventure Studio starting on port 7860 (log: $STUDIO_LOG_DIR/gradio.log)"
