"""Diagnostic-only recorder. Run the existing assertions unchanged."""
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

from playwright.sync_api import Browser

from gradio_browser_lighthouse import run as lighthouse_guard_prefix
from gradio_browser_lighthouse_cross_room_guards import run as cross_room_guards
from gradio_browser_room_background import run_connections


def run(case, root):
    root.mkdir(parents=True, exist_ok=True)
    capture = root / "events.jsonl"
    original_new_page = Browser.new_page
    started = time.monotonic()

    def record(event, data):
        with capture.open("a", encoding="utf-8") as file:
            file.write(json.dumps([round(time.monotonic() - started, 3), event, data], ensure_ascii=False) + "\n")

    def instrument(browser, *args, **kwargs):
        page = original_new_page(browser, *args, **kwargs)
        page.add_init_script("""(() => {
          const ids = ['native-room', 'native-hotspot', 'native-connection-target',
            'native-connection-save', 'native-condition-sequence', 'native-condition-object',
            'native-condition-state', 'native-condition-save', 'native-project-report'];
          const selectors = ids.map(id => '#' + id).join(',');
          document.addEventListener('click', event => {
            if (!(event.target instanceof Element)) return;
            const source = event.target.closest(selectors + ',[role="option"]');
            if (!source) return;
            const fields = ids.map(id => [id, document.querySelector('#' + id + ' input,#' + id + ' textarea')?.value]);
            console.debug('selector-probe:' + JSON.stringify([source.id, source.getAttribute('role'),
              source.textContent?.trim().slice(0,200), fields]));
          }, true);
        })();""")

        def request(req):
            if req.method != "POST" or "/queue/join" not in req.url:
                return
            try:
                payload = req.post_data_json
            except Exception:
                return
            if not isinstance(payload, dict):
                return
            # Ignore bulky uploads; enum IDs and small operands explain the callback.
            data = [v if isinstance(v, (int, float, bool, type(None))) or
                    (isinstance(v, str) and len(v) < 360) else type(v).__name__
                    for v in payload.get("data", [])]
            record("queue", [payload.get("fn_index"), payload.get("trigger_id"), data])

        page.on("request", request)
        page.on("pageerror", lambda error: record("pageerror", str(error)))
        page.on("console", lambda event: record("console", event.text)
                if event.text.startswith("selector-probe:") or event.type == "error" else None)
        return page

    with patch.object(Browser, "new_page", instrument):
        if case == "lighthouse-exact-prefix":
            lighthouse_guard_prefix(Path("/tmp/lighthouse-story/lighthouse.studio.json"),
                                    root / "existing-test", Path("/unused-compiler"))
        else:
            {"connections": run_connections, "cross-room-guards": cross_room_guards}[case](root / "existing-test")


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]))
