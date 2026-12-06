#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
derived_data="${BUILD_DIR:-$PWD/build}"
xz_include="${XZ_INCLUDE_DIR:-$(brew --prefix xz)/include}"
if [[ ! -f "$xz_include/lzma.h" ]]; then
    echo 'Install xz with Homebrew or set XZ_INCLUDE_DIR to its include directory.' >&2
    exit 1
fi
for scheme in cmdMultiPatch MultiPatcher; do
    xcodebuild -project MultiPatch.xcodeproj -scheme "$scheme" -configuration Release \
        -destination 'platform=macOS' -derivedDataPath "$derived_data" \
        XZ_INCLUDE_DIR="$xz_include" CODE_SIGNING_ALLOWED=NO build
done
python3 tests/test_cli.py "$derived_data/Build/Products/Release/cmdMultiPatch"
