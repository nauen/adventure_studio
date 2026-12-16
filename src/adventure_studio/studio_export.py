"""Deterministic, explicit SCUMM export for the local Studio UI.

No compiler download, no implicit network requests. The external ScummC tree
is staged in a private temporary directory because the legacy linker uses
working-directory resources and the adapter copies generated inventory icons.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .scumm_toolchain import compile_story_game
from .scumm_project import canonical_json, export_document, parse_document
from .story_document import build_story_document, canonical_story_json, parse_story_document


def _publish_game_zip(game: Path, document_name: str, content: str,
                      heading: str, destination: Path,
                      story_json: str | None = None, *, include_goal_manifest: bool = False,
                      launch_command: str = "scummvm --path=. tentacle",
                      player_package: bool = False) -> None:
    files = {"tentacle.000": (game / "tentacle.000").read_bytes(),
             "tentacle.001": (game / "tentacle.001").read_bytes(),
             "README.txt": (heading + f"\nScummVM: {launch_command}\n"
                            "This uses a temporary DOTT compatibility identity.\n").encode("utf-8")}
    # The game directory is fresh and the native staging step has already
    # validated the exact SOU against the authored sound plan.
    voice_file = game / "tentacle.sou"
    if voice_file.is_file():
        files[voice_file.name] = voice_file.read_bytes()
    if not player_package:
        files[document_name] = content.encode("utf-8")
        from .scumm_build_dependencies import DEPENDENCY_REPORT_NAME
        dependency_report = game / DEPENDENCY_REPORT_NAME
        if dependency_report.is_file():
            files[DEPENDENCY_REPORT_NAME] = dependency_report.read_bytes()
        from .scumm_link_bundle import LINK_BUNDLE_NAME
        linker_bundle = game / LINK_BUNDLE_NAME
        if linker_bundle.is_file():
            files[LINK_BUNDLE_NAME] = linker_bundle.read_bytes()
        if story_json is not None:
            files["story.json"] = story_json.encode("utf-8")
        if include_goal_manifest:
            # Diagnostic metadata from the actual linked game, not a second export.
            files["game-goal.json"] = (game / "game-goal.json").read_bytes()
    # Publish a complete archive on the destination filesystem, without
    # replacing a file another writer created during compilation.
    with tempfile.TemporaryDirectory(prefix=".adventure-studio-zip-", dir=destination.parent) as tmp:
        temporary_zip = Path(tmp) / "adventure.zip"
        with ZipFile(temporary_zip, "w", compression=ZIP_DEFLATED) as archive:
            for filename, payload in sorted(files.items()):
                entry = ZipInfo(filename, date_time=(1980, 1, 1, 0, 0, 0))
                entry.compress_type = ZIP_DEFLATED
                entry.external_attr = 0o644 << 16
                archive.writestr(entry, payload)
        try:
            os.link(temporary_zip, destination)
        except FileExistsError as error:
            raise ValueError("Output ZIP already exists; choose a new name") from error


def _compile_export(build, cloned, game, runner, **options):
    def run_tool(args, **kwargs):
        # Keep stdout available for build logs. The default editor runner
        # captures stderr so a failed tool's own diagnostic isn't discarded.
        if runner is subprocess.run and not {"stderr", "capture_output"} & kwargs.keys():
            kwargs["stderr"] = subprocess.PIPE
        return runner(args, **kwargs)

    try:
        compile_story_game(build, cloned, game, runner=run_tool, **options)
    except subprocess.CalledProcessError as error:
        detail = error.stderr or error.output
        if not detail:
            raise
        if isinstance(detail, bytes):
            detail = detail.decode("utf-8", errors="replace")
        compact = detail.replace(str(build.parent) + os.sep, "").strip()
        if not compact:
            raise
        cmd = error.cmd[0] if isinstance(error.cmd, (list, tuple)) else error.cmd
        tool = Path(cmd).name if cmd else "ScummC"
        raise RuntimeError(f"{tool}: " + "\n".join(compact.splitlines()[-4:])[:800]) from error


def export_playable(raw: str, scummc_directory: Path, zip_path: Path,
                    runner=subprocess.run) -> Path:
    """Validate, compile, then publish one ZIP; failed builds leave no ZIP."""
    canonical = canonical_story_json(parse_story_document(raw))
    upstream = Path(scummc_directory).resolve()
    if not (upstream / "examples" / "road" / "common.scc").is_file():
        raise ValueError("ScummC directory needs examples/road/common.scc")
    if zip_path.exists():
        raise ValueError("Output ZIP already exists; choose a new name")
    if not zip_path.parent.is_dir():
        raise ValueError("Output ZIP parent directory does not exist")
    with tempfile.TemporaryDirectory(prefix="adventure-studio-scumm-") as tmp:
        staging = Path(tmp)
        build = staging / "build"
        game = staging / "game"
        cloned = staging / "scummc"
        # The upstream ScummC examples are mutable scratch inputs; cloning
        # protects the user's checkout from generated inventory BMPs.
        shutil.copytree(upstream, cloned)
        build_story_document(canonical, build)
        _compile_export(build, cloned, game, runner)
        _publish_game_zip(game, "story.json", canonical,
                          "Adventure Studio SCUMM v6 research preview", zip_path)
    return zip_path


def export_native_project(raw: str, scummc_directory: Path, zip_path: Path,
                          runner=subprocess.run, story_raw: str | None = None,
                          language_catalog_raw: str | None = None, *, native_inspection=None, native_boot_value=None,
                          write_room_names: bool = False, write_dependency_report: bool = False,
                          write_linker_bundle: bool = False, player_package: bool = False) -> Path:
    """Build a validated GameDocument, including authored interaction sequences."""
    if player_package and (native_inspection is not None or native_boot_value is not None):
        raise ValueError("Ein Testspiel ist kein Paket zur Weitergabe.")
    if story_raw is not None:
        from .studio_sequences import compose_story_project
        from .story_document import canonical_story_json, parse_story_document
        story_raw = canonical_story_json(parse_story_document(story_raw))
        raw = compose_story_project(story_raw, raw)
    document = parse_document(raw)
    if native_boot_value is not None:
        from .scumm_native_inspection import diagnostic_boot_value
        native_boot_value = diagnostic_boot_value(document, native_boot_value, native_inspection)
    canonical = canonical_json(document)
    upstream = Path(scummc_directory).resolve()
    if not (upstream / "examples" / "road" / "common.scc").is_file():
        raise ValueError("ScummC directory needs examples/road/common.scc")
    if zip_path.exists():
        raise ValueError("Output ZIP already exists; choose a new name")
    if not zip_path.parent.is_dir():
        raise ValueError("Output ZIP parent directory does not exist")
    with tempfile.TemporaryDirectory(prefix="adventure-studio-native-") as tmp:
        staging = Path(tmp)
        build = staging / "build"
        resources = build / "resources"
        resources.mkdir(parents=True)
        game = staging / "game"
        cloned = staging / "scummc"
        shutil.copytree(upstream, cloned)
        (build / "project.json").write_text(canonical, encoding="utf-8")
        export_document(document, resources)
        screen_language_gui = False
        if language_catalog_raw is not None:
            from .localization import parse_catalog
            from .scumm_language_package import build_language_package
            from .scumm_toolchain import _tool
            font = Path(os.environ.get("ADVENTURE_STUDIO_LATIN_FONT",
                                       "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
            build_language_package(language_catalog_raw, font, font,
                                   _tool(cloned, "char"), resources)
            # Text-only projects need the same visible choice as voiced ones.
            screen_language_gui = len(parse_catalog(language_catalog_raw).languages) > 1
        options = {"native_inspection": native_inspection} if native_inspection is not None else {}
        if native_boot_value is not None:
            options["native_boot_value"] = native_boot_value
        if write_room_names:
            options["write_room_names"] = True
        if write_dependency_report and not player_package:
            options["write_dependency_report"] = True
        if write_linker_bundle and not player_package:
            options["write_linker_bundle"] = True
        _compile_export(build, cloned, game, runner,
                        localize_story=language_catalog_raw is not None,
                        screen_language_gui=screen_language_gui, **options)
        if native_inspection is None:
            _publish_game_zip(game, "project.json", canonical,
                              "Adventure Studio native SCUMM v6 project", zip_path,
                              story_json=story_raw, include_goal_manifest=True, player_package=player_package)
        else:
            launch = "scummvm --path=. --savepath=. --config=./diagnostic.ini -d1"
            heading = "Adventure Studio Diagnosetest, kein Spiel zur Weitergabe"
            if native_boot_value is not None:
                name, value = native_boot_value
                launch += f" --boot-param={value}"
                heading += f"\nTeststartwert: {name} = {value}"
            _publish_game_zip(game, "project.json", canonical, heading, zip_path,
                              story_json=story_raw, include_goal_manifest=True,
                              launch_command=launch + " tentacle")
    return zip_path
