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
  compiler="$(find "$1" -type f -name scc -executable -print -quit)"
  test -n "$compiler"
  cost="$(find "$1" -type f -name cost -executable -print -quit)"
  test -n "$cost"
  test -n "$(find "$1" -type f -name sld -executable -print -quit)"
  test -s "$1/examples/road/vera-gui.char"
  test -z "$(find "$1" -xtype l -print -quit)"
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

# The managed toolchain needs only the base Debian archive. An unrelated
# repository shipped by the Dev Container (such as Yarn) need not be usable.
# This changes only these invocations; signature checks and system sources stay intact.
apt_sources=()
if [[ -f /etc/apt/sources.list.d/debian.sources ]]; then
  apt_sources=(-o Dir::Etc::sourcelist=/etc/apt/sources.list.d/debian.sources -o Dir::Etc::sourceparts=-)
fi
sudo apt-get "${apt_sources[@]}" -o Acquire::Retries=4 -o Acquire::http::Timeout=45 update
sudo env DEBIAN_FRONTEND=noninteractive apt-get "${apt_sources[@]}" -y --no-install-recommends -o Acquire::Retries=4 -o Acquire::http::Timeout=45 install build-essential bison flex xsltproc pkg-config libglib2.0-dev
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
sed -i 's@$(SRCDIR)/man/%.xml@$(SRCDIR)/man/tools/%.xml@g; s@$(SRCDIR)/man/header.xslt@$(SRCDIR)/man/tools/header.xslt@g' "$stage/Makefile.target"
(
  cd "$stage"
  ./configure
  make -j2
  make -C examples/road
)
# configure emits an absolute Makefile link into the temporary build root.
# Keep internal links relative before publishing so the profile can be copied
# for export without depending on the former staging directory.
while IFS= read -r -d '' link; do
  target="$(readlink -- "$link")"
  relative="$(realpath --relative-to="$(dirname -- "$link")" -- "$target")"
  ln -sfn -- "$relative" "$link"
done < <(find "$stage" -type l -lname "$stage/*" -print0)
verify_profile "$stage"
printf '%s %s\n' "$SCUMMC_REVISION" "$SCUMMC_PROFILE" > "$stage/.adventure-studio-revision"
mv -T -- "$stage" "$SCUMMC_DIRECTORY"
verify_profile "$SCUMMC_DIRECTORY"
echo "Pinned ScummC $SCUMMC_REVISION ($SCUMMC_PROFILE) built at $SCUMMC_DIRECTORY"
