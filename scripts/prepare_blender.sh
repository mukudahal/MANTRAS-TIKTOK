#!/usr/bin/env bash
set -euo pipefail
root=$(realpath -m "${1:?Usage: prepare_blender.sh CACHE_DIR}")
mkdir -p "$root"
version=4.5.13
filename="blender-$version-linux-x64.tar.xz"
url="https://download.blender.org/release/Blender4.5"
curl -fLsS --retry 2 --connect-timeout 20 --max-time 90 "$url/blender-$version.sha256" -o "$root/checksums"
awk -v f="$filename" '$2==f || $2=="*"f {print $1"  "f}' "$root/checksums" > "$root/expected"
test "$(wc -l < "$root/expected")" -eq 1
if ! (cd "$root" && sha256sum -c expected); then
  curl -fLsS --retry 2 --connect-timeout 20 --max-time 300 "$url/$filename" -o "$root/$filename.part"
  (cd "$root" && sed "s|  $filename$|  $filename.part|" expected | sha256sum -c -)
  mv "$root/$filename.part" "$root/$filename"
fi
tar -xJf "$root/$filename" -C "$root"
blender="$root/blender-$version-linux-x64/blender"
"$blender" --version
revision=d9648f3257a0b9712281d466245f30d656250154
if [[ ! -d "$root/mpfb/.git" ]]; then
  git init "$root/mpfb"
  git -C "$root/mpfb" remote add origin https://github.com/makehumancommunity/mpfb2.git
fi
git -C "$root/mpfb" fetch --depth 1 origin "$revision"
git -C "$root/mpfb" checkout --detach "$revision"
test "$(git -C "$root/mpfb" rev-parse HEAD)" = "$revision"
git -C "$root/mpfb" diff --quiet HEAD
mkdir -p "$root/extension"
"$blender" --background --command extension build --source-dir "$root/mpfb/src/mpfb" --output-dir "$root/extension"
archives=("$root"/extension/mpfb-*.zip)
test "${#archives[@]}" -eq 1
"$blender" --background --command extension install-file --repo user_default --enable "${archives[0]}"
printf '%s\n' "$blender" > "$root/blender-path.txt"
sha256sum "$root/$filename" "${archives[0]}" > "$root/asset-checksums.txt"
