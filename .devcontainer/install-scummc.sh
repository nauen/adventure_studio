#!/usr/bin/env bash
set -euo pipefail

# Build a separately managed profile. Never patch a user-selected ScummC.
SCUMMC_REVISION="2f61ce0f7b5051e920876dc4b71935dc99f38fff"
SCUMMC_PROFILE="v6-walkbox-cost-abi2"
SCUMMC_ROOT="${HOME}/.cache/adventure-studio"
SCUMMC_DIRECTORY="$SCUMMC_ROOT/scummc-$SCUMMC_PROFILE"
PROFILE_PATCHES="$(cd "$(dirname "${BASH_SOURCE[0]}")/../scripts" && pwd)"
WALKBOX_PATCH="$PROFILE_PATCHES/scummc-v6-geometric-walkbox.patch"
COSTUME_SOUND_PATCH="$PROFILE_PATCHES/scummc-v6-classic-costume-sound.patch"

verify_profile() {
  local compiler cost
  compiler="$(find "$1" -type f -name scc -perm -111 -print -quit)"
  test -n "$compiler"
  cost="$(find "$1" -type f -name cost -perm -111 -print -quit)"
  test -n "$cost"
  test -n "$(find "$1" -type f -name sld -perm -111 -print -quit)"
  test -s "$1/examples/road/vera-gui.char"
  python -c 'from pathlib import Path; import sys; assert all(not p.is_symlink() or p.exists() for p in Path(sys.argv[1]).rglob("*")), "Broken ScummC profile symlink"' "$1"
  python -c 'from pathlib import Path; import sys; from adventure_studio.scumm_walkbox_compiler_profile import verify_geometric_walkbox_compiler; verify_geometric_walkbox_compiler(Path(sys.argv[1]).resolve())' "$compiler"
  python -c 'from pathlib import Path; import sys; from adventure_studio.scumm_costume_sound_profile import verify_classic_costume_sound_compiler; verify_classic_costume_sound_compiler(Path(sys.argv[1]).resolve())' "$cost"
}

if test -f "$SCUMMC_DIRECTORY/.adventure-studio-revision" && test "$(cat "$SCUMMC_DIRECTORY/.adventure-studio-revision")" = "$SCUMMC_REVISION $SCUMMC_PROFILE"; then
  verify_profile "$SCUMMC_DIRECTORY"
  echo "ScummC profile already installed at $SCUMMC_DIRECTORY"
  exit 0
fi
if test -e "$SCUMMC_DIRECTORY"; then
  echo "Cannot replace unrecognized ScummC profile directory: $SCUMMC_DIRECTORY" >&2
  exit 1
fi

# Install the native build prerequisites only through the supported platform's
# package manager. Homebrew itself and Xcode command line tools are user prerequisites.
case "$(uname -s):$(uname -m)" in
  Linux:*)
    # Keep unrelated apt sources out of these invocations; signature checks stay intact.
    apt_sources=()
    if [[ -f /etc/apt/sources.list.d/debian.sources ]]; then
      apt_sources=(-o Dir::Etc::sourcelist=/etc/apt/sources.list.d/debian.sources -o Dir::Etc::sourceparts=-)
    fi
    sudo apt-get "${apt_sources[@]}" -o Acquire::Retries=4 -o Acquire::http::Timeout=45 update
    sudo env DEBIAN_FRONTEND=noninteractive apt-get "${apt_sources[@]}" -y --no-install-recommends -o Acquire::Retries=4 -o Acquire::http::Timeout=45 install build-essential bison flex xsltproc pkg-config libglib2.0-dev
    ;;
  Darwin:arm64)
    command -v brew >/dev/null || { echo "Apple Silicon: Bitte zuerst Homebrew und Xcode Command Line Tools installieren." >&2; exit 1; }
    xcode-select -p >/dev/null || { echo "Apple Silicon: Bitte zuerst xcode-select --install ausführen." >&2; exit 1; }
    HOMEBREW_NO_AUTO_UPDATE=1 brew install bison flex pkgconf glib libxslt
    export PATH="$(brew --prefix bison)/bin:$(brew --prefix flex)/bin:$(brew --prefix libxslt)/bin:$PATH"
    python -c 'import sys; assert sys.byteorder == "little"'
    ;;
  *)
    echo "Managed ScummC build supported on Linux and Apple Silicon macOS." >&2
    exit 1
    ;;
esac
mkdir -p "$SCUMMC_ROOT"
stage="$(mktemp -d "$SCUMMC_ROOT/.scummc-$SCUMMC_PROFILE.XXXXXX")"
trap 'rm -rf -- "$stage"' EXIT
git -C "$stage" init
git -C "$stage" fetch --depth 1 https://github.com/AlbanBedel/scummc.git "$SCUMMC_REVISION"
git -C "$stage" checkout --detach FETCH_HEAD
git -C "$stage" apply --check "$WALKBOX_PATCH" "$COSTUME_SOUND_PATCH"
git -C "$stage" apply "$WALKBOX_PATCH" "$COSTUME_SOUND_PATCH"

test -f "$stage/man/tools/scc.xml"
test -f "$stage/man/tools/header.xslt"
grep -Fq '$(SRCDIR)/man/%.xml' "$stage/Makefile.target"
# Portable in-place text corrections; keep both compiler ABI patches identical.
python - "$stage" "$(uname -s):$(uname -m)" <<'PY'
from pathlib import Path
import sys
stage = Path(sys.argv[1])
makefile = stage / "Makefile.target"
text = makefile.read_text()
makefile.write_text(text.replace("$(SRCDIR)/man/%.xml", "$(SRCDIR)/man/tools/%.xml")
                         .replace("$(SRCDIR)/man/header.xslt", "$(SRCDIR)/man/tools/header.xslt"))
if sys.argv[2] == "Darwin:arm64":
    configure = stage / "configure"
    text = configure.read_text()
    old = "i[3-9]86|x86_64|alpha)"
    assert old in text, "Pinned configure endian detection changed"
    configure.write_text(text.replace(old, "i[3-9]86|x86_64|alpha|arm64)"))
PY
(
  cd "$stage"
  ./configure
  make -j2
  make -C examples/road
)
# configure emits an absolute Makefile link into the temporary build root.
# Keep internal links relative before publishing so the profile can be copied
# for export without depending on the former staging directory.
python - "$stage" <<'PY'
from pathlib import Path
import os, sys
stage = Path(sys.argv[1])
for link in stage.rglob("*"):
    if link.is_symlink():
        target = os.readlink(link)
        if target.startswith(str(stage) + "/"):
            link.unlink()
            link.symlink_to(os.path.relpath(target, link.parent))
PY
verify_profile "$stage"
printf '%s %s\n' "$SCUMMC_REVISION" "$SCUMMC_PROFILE" > "$stage/.adventure-studio-revision"
# Publish the verified staging directory as one unit; never replace unknown data.
python - "$stage" "$SCUMMC_DIRECTORY" <<'PY'
from pathlib import Path
import sys
stage, destination = map(Path, sys.argv[1:])
if destination.exists() or destination.is_symlink():
    raise SystemExit(f"Cannot replace existing ScummC profile: {destination}")
stage.rename(destination)
PY
verify_profile "$SCUMMC_DIRECTORY"
echo "Pinned ScummC $SCUMMC_REVISION ($SCUMMC_PROFILE) built at $SCUMMC_DIRECTORY"
