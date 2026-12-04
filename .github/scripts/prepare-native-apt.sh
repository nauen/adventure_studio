#!/usr/bin/env bash
set -euo pipefail
# Hosted Ubuntu can select its regional server through a mirror+file source.
mirror_list=/etc/apt/apt-mirrors.txt
regional_archive='https?://[^/]+\.archive\.ubuntu\.com/'
while IFS= read -r -d '' file; do
    sudo sed -Ei 's@https?://([a-zA-Z0-9.-]+\.)?archive\.ubuntu\.com/ubuntu@https://archive.ubuntu.com/ubuntu@g' "$file"
done < <(
    find /etc/apt -maxdepth 2 -type f \( -name '*.list' -o -name '*.sources' \) -print0
    if [[ -f "$mirror_list" ]]; then printf '%s\0' "$mirror_list"; fi
)
# The native toolchain needs only Ubuntu packages. Disable dedicated Microsoft
# source files on this ephemeral CI runner; a vendor 403 must not block apt.
while IFS= read -r -d '' file; do
    if grep -q 'packages.microsoft.com/ubuntu/' "$file" && ! grep -Eq 'archive\.ubuntu\.com|security\.ubuntu\.com|mirror:' "$file"; then
        sudo mv "$file" "$file.disabled-native-ci"
    fi
done < <(find /etc/apt/sources.list.d -maxdepth 1 -type f \( -name '*.list' -o -name '*.sources' \) -print0)
# Verify the actual APT index targets rather than assuming a particular file.
sudo apt-get -o Acquire::Retries=3 -o Acquire::https::Timeout=45 -o Acquire::http::Timeout=45 update
targets="$(apt-get indextargets --format '$(URI)')"
printf '%s\n' "$targets"
if grep -Eq "$regional_archive" <<< "$targets" ||
    { [[ -f "$mirror_list" ]] && sudo grep -Eq "$regional_archive" "$mirror_list"; }; then
    echo 'Unexpected regional Ubuntu archive remains active' >&2
    exit 1
fi
