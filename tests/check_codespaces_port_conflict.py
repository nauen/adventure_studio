"""One isolated Phase-5 launch probe; requires local port 7860 to be free."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
from threading import Thread
from urllib.request import urlopen


class LocalApp(BaseHTTPRequestHandler):
    config = {}
    def do_GET(self):
        if self.path != "/config":
            self.send_error(404)
            return
        body = json.dumps(self.config).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def start_again(config, *, expected):
    class Handler(LocalApp):
        pass

    Handler.config = config
    with ThreadingHTTPServer(("127.0.0.1", 7860), Handler) as server:
        runner = Thread(target=server.serve_forever)
        runner.start()
        try:
            def assert_still_there():
                with urlopen("http://127.0.0.1:7860/config", timeout=2) as reply:
                    assert json.load(reply) == config

            assert_still_there()
            result = subprocess.run(
                ["bash", ".devcontainer/start-studio.sh"], cwd=Path(__file__).resolve().parents[1],
                capture_output=True, text=True, timeout=10,
            )
            assert result.returncode == expected, (result.returncode, result.stdout, result.stderr)
            assert "7860" in (result.stdout if expected == 0 else result.stderr)
            assert_still_there()
        finally:
            server.shutdown()
            runner.join()


if __name__ == "__main__":
    start_again({"title": "Another App", "components": []}, expected=1)
    start_again({"title": "Adventure Studio", "components": []}, expected=1)
    start_again({"title": "Adventure Studio", "components": [
        {"props": {"elem_id": "studio-project-file"}},
    ]}, expected=0)
