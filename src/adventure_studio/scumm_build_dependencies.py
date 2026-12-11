"""Collect the pinned ScummC -d dependency lists without publishing staging paths."""
from pathlib import Path
from tempfile import TemporaryDirectory


DEPENDENCY_REPORT_NAME = "ressourcen-abhaengigkeiten.txt"


def compiler_dependencies(compiler, source, search, project, upstream, road, runner):
    """Run the same v6 parser with dependency output and relative staging paths."""
    root = project.parent.parent
    roots = (("Projekt", project), ("ScummC", upstream))

    # The pinned tool prints paths as unescaped words. Keep the private,
    # possibly space-containing staging prefix out of its input names.
    def relative(path):
        return str(Path(path).relative_to(root))

    with TemporaryDirectory(prefix=".deps-", dir=root) as work:
        report = Path(work) / "dependencies"
        command = [str(compiler), "-V", "6", "-d"]
        for include in (upstream / "include", project, road):
            command.extend(("-I", relative(include)))
        command.extend(("-R", relative(search), "-o", relative(report), relative(source)))
        runner(command, check=True, cwd=root)
        if not report.is_file():
            raise ValueError("ScummC hat keine Abhängigkeitsliste geschrieben.")
        lines = report.read_text(encoding="utf-8").splitlines()

    target = source.with_suffix(".roobj").name + ":"
    if len(lines) != 1 or not lines[0].startswith(target):
        raise ValueError("Die ScummC-Abhängigkeitsliste passt nicht zur Quelldatei.")
    items = set()
    for entry in lines[0][len(target):].split():
        path = (root / entry).resolve()
        for label, base in roots:
            if path.is_relative_to(base.resolve()) and path.is_file():
                items.add(f"{label}/{path.relative_to(base.resolve()).as_posix()}")
                break
        else:
            raise ValueError("ScummC meldet eine fehlende Datei oder eine Datei außerhalb des Spielpaket-Baus.")
    if not items:
        raise ValueError("Die ScummC-Abhängigkeitsliste enthält keine Eingabedateien.")
    return tuple(sorted(items))
