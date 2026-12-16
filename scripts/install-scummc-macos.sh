#!/usr/bin/env bash
# Build the pinned classic-v6 compiler beside Studio on Apple Silicon.
set -euo pipefail

if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
    printf '%s\n' 'Dieses Compilerprofil ist für macOS auf Apple Silicon (arm64).' >&2
    exit 1
fi

revision=2f61ce0f7b5051e920876dc4b71935dc99f38fff
stamp="$revision macos-arm64-walkbox-cost-abi2"
cache="$HOME/.cache/adventure-studio"
destination="$cache/scummc-v6-macos-arm64-abi2"
patches="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
walkbox_patch="$patches/scummc-v6-geometric-walkbox.patch"
costume_patch="$patches/scummc-v6-classic-costume-sound.patch"
marker=.adventure-studio-revision

check_profile() {
    local compiler linker cost
    compiler=$(find "$1" -type f -name scc -print -quit)
    linker=$(find "$1" -type f -name sld -print -quit)
    cost=$(find "$1" -type f -name cost -print -quit)
    test -x "$compiler" && test -x "$linker" && test -x "$cost" && test -s "$1/examples/road/vera-gui.char" || return 1
    file -b "$compiler" | grep -q 'Mach-O.*arm64' || return 1
    file -b "$linker" | grep -q 'Mach-O.*arm64' || return 1
    file -b "$cost" | grep -q 'Mach-O.*arm64' || return 1
    PYTHONPATH="$patches/../src${PYTHONPATH:+:$PYTHONPATH}" python3 -c '
from pathlib import Path
import sys
from adventure_studio.scumm_walkbox_compiler_profile import verify_geometric_walkbox_compiler
from adventure_studio.scumm_costume_sound_profile import verify_classic_costume_sound_compiler
verify_geometric_walkbox_compiler(Path(sys.argv[1]).resolve())
verify_classic_costume_sound_compiler(Path(sys.argv[2]).resolve())
' "$compiler" "$cost"
}

show_path() {
    printf 'Compilerprofil: %s\n' "$destination"
    printf 'Studio starten: ADVENTURE_STUDIO_SCUMMC=%q python3 -m adventure_studio.studio_gradio\n' "$destination"
}

if [[ -f "$destination/$marker" && $(cat "$destination/$marker") == "$stamp" ]]; then
    check_profile "$destination"
    show_path
    exit 0
fi
if [[ -e "$destination" || -L "$destination" ]]; then
    printf 'Vorhandenes unbekanntes Compilerprofil bleibt unverändert: %s\n' "$destination" >&2
    exit 1
fi

if ! command -v brew >/dev/null || ! brew list --versions bison flex pkgconf glib libxslt >/dev/null; then
    printf '%s\n' 'Zuerst die Build-Abhängigkeiten installieren: brew install bison flex pkgconf glib libxslt' >&2
    exit 1
fi
export PATH="$(brew --prefix bison)/bin:$(brew --prefix flex)/bin:$(brew --prefix libxslt)/bin:$PATH"
python3 -c 'import sys; assert sys.byteorder == "little"'
mkdir -p "$cache"
stage=$(mktemp -d "$cache/.scummc-macos-arm64.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT

git -C "$stage" init
git -C "$stage" fetch --depth 1 https://github.com/AlbanBedel/scummc.git "$revision"
git -C "$stage" checkout --detach FETCH_HEAD
git -C "$stage" apply --check "$walkbox_patch" "$costume_patch"
git -C "$stage" apply "$walkbox_patch" "$costume_patch"
(
    cd "$stage"
    test -f man/tools/scc.xml
    test -f man/tools/header.xslt
    grep -Fq '$(SRCDIR)/man/%.xml' Makefile.target
    grep -Fq '|x86_64|alpha)' configure
    sed -i '' 's@$(SRCDIR)/man/%.xml@$(SRCDIR)/man/tools/%.xml@g; s@$(SRCDIR)/man/header.xslt@$(SRCDIR)/man/tools/header.xslt@g' Makefile.target
    sed -i '' 's/|x86_64|alpha)/|x86_64|alpha|arm64)/' configure
    ./configure
    make -j2
    make -C examples/road
)
check_profile "$stage"
# Make configure's links survive moving or copying the compiler profile.
python3 - "$stage" <<'PY'
from pathlib import Path
import os
import sys

stage = Path(sys.argv[1]).resolve()
for path in stage.rglob("*"):
    if not path.is_symlink():
        continue
    target = Path(os.readlink(path))
    if target.is_absolute() and target.is_relative_to(stage):
        path.unlink()
        path.symlink_to(os.path.relpath(target, path.parent))
PY
printf '%s\n' "$stamp" > "$stage/$marker"
python3 - "$stage" "$destination" <<'PY'
import os
from pathlib import Path
import sys

stage, destination = map(Path, sys.argv[1:])
# mkdir is exclusive: never overwrite any existing profile, even a symlink.
lock = destination.with_name(destination.name + ".installing")
lock.mkdir()
try:
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    stage.rename(destination)
finally:
    lock.rmdir()
PY
check_profile "$destination"
show_path
