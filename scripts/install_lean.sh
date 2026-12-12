#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
version=4.19.0
platform=darwin_aarch64
test "$(uname -sm)" = "Darwin arm64"
mkdir -p .toolchains
archive="lean-$version-$platform.tar.zst"
curl --fail --location --output ".toolchains/$archive" \
  "https://github.com/leanprover/lean4/releases/download/v$version/$archive"
printf "%s  %s\n" "94d4246fd90a152a4819419498d3e45c941a31638a57a0a8e32561494ab6cea7" ".toolchains/$archive" | shasum -a 256 -c -
tar -xf ".toolchains/$archive" -C .toolchains
".toolchains/lean-$version-$platform/bin/lean" verification/lean/Witness.lean
