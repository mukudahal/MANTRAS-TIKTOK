#!/usr/bin/env bash
set -euo pipefail

cache_dir=${1:?Usage: bash scripts/prepare_nepali_voice.sh CACHE_DIRECTORY}
mkdir -p "$cache_dir"
cache_dir=$(cd "$cache_dir" && pwd)
vits_revision=2e561ba58618d021b5b8323d3765880f7e0ecfdb
model_revision=2a25b14d913131f0673ef2bcab7b2fa4eade28d1
weights_sha=2eddfa14bcc4f4b4780d525da0a5233dd76957d5e09f36312952112f533e57b4
config_sha=1bd6939f412afcf249618c1bb80064043a0f46691f088828a09ee408b0a6a1be

download_model_file() (
  local filename=$1 expected=$2 target="$cache_dir/$1"
  if [[ -f "$target" && ! -L "$target" ]] && printf '%s  %s\n' "$expected" "$target" | sha256sum -c -; then
    return
  fi
  local tmp
  tmp=$(mktemp "$cache_dir/.$filename.XXXXXX")
  trap 'rm -f -- "$tmp"' EXIT
  curl -fLsS --retry 2 --retry-connrefused --connect-timeout 20 --max-time 180 \
    "https://huggingface.co/Dragneel/nepali-vits-tts/resolve/$model_revision/$filename" \
    -o "$tmp"
  printf '%s  %s\n' "$expected" "$tmp" | sha256sum -c -
  mv -fT -- "$tmp" "$target"
)

download_model_file G_100000.pth "$weights_sha"
download_model_file nepali_base.json "$config_sha"

if [[ ! -d "$cache_dir/vits/.git" ]]; then
  git clone --no-checkout https://github.com/jaywalnut310/vits.git "$cache_dir/vits"
  git -C "$cache_dir/vits" checkout --detach "$vits_revision"
fi
test "$(git -C "$cache_dir/vits" rev-parse HEAD)" = "$vits_revision"
git -C "$cache_dir/vits" diff --quiet HEAD

cd "$cache_dir/vits/monotonic_align"
mkdir -p monotonic_align
python setup.py build_ext --inplace
