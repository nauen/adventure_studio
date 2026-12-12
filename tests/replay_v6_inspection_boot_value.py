"""Observe the configured and default boot arguments in the same authored diagnostic."""
import json
from pathlib import Path
import sys

from check_v6_named_native_inspection import native
from gradio_browser_v6_inspection_boot_value import START, VALUE


def verify(output):
    normal, diagnostic = (output / "normal-430.zip", output / "diagnostic-430.zip")
    for label, parameter, readings in (("chosen", START, (START, START + 1)),
                                       ("default", None, (0, 1))):
        folder = output / label
        folder.mkdir(parents=True, exist_ok=True)
        native(normal, diagnostic, folder, value=VALUE, readings=readings,
               run_control=parameter is None, warmup_verb=None, native_boot_param=parameter)
    (output / "native-inspection-boot-value.json").write_text(json.dumps({
        label: json.loads((output / label / "native-inspection.json").read_text())
        for label in ("chosen", "default")
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
