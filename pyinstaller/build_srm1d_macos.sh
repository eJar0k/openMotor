#!/usr/bin/env bash
# Builds dist/openMotor-srm1d.app (Apple Silicon) with the srm_1d transient
# solver bundled, and the disk image dist/openMotor-srm1d-<version>-macos-arm64.dmg
# holding the app, a link to Applications and the tester notes.
#
#   pyinstaller/build_srm1d_macos.sh <srm_1d source> [version]
#
# <srm_1d source>  What pip installs as srm_1d: a local checkout folder, or a
#                  git URL pinned to a tag, e.g.
#                  "git+https://github.com/eJar0k/srm_1d@v0.9.0-alpha.1".
# [version]        The release version for the bundle and the disk image name.
#
# Environment: PYTHON (a Python 3.10, default python3), VENV (default
# build/venv-srm1d-macos), MACOSX_DEPLOYMENT_TARGET (default 12.0: the oldest
# macOS the bundled scipy and scikit-image support; it also applies to what
# this script compiles, scikit-fmm and openMotor's Cython module).
# Needs Xcode's command-line tools. Numba ships no Intel-Mac wheels, so this
# builds for Apple Silicon only.
set -euo pipefail

SRM1D="$1"
VERSION="${2:-0.0.0}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
VENV="${VENV:-$ROOT/build/venv-srm1d-macos}"
export MACOSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-12.0}"

cd "$ROOT"
[ -x "$VENV/bin/python" ] || "$PYTHON" -m venv "$VENV"
PY="$VENV/bin/python"

"$PY" -m pip install --upgrade pip
"$PY" -m pip install -r requirements-srm1d.txt
# srm_1d's dependencies are pinned above; --no-deps keeps those pins.
"$PY" -m pip install --no-deps --force-reinstall "$SRM1D"

# Generated sources, as `python setup.py build_ui` and `build_ext` make them.
for form in uilib/views/forms/*.ui; do
    "$PY" -m PyQt6.uic.pyuic -o "uilib/views/$(basename "$form" .ui)_ui.py" "$form"
done
"$PY" setup.py build_ext --inplace

SRM1D_APP_VERSION="$VERSION" "$PY" -m PyInstaller --noconfirm --clean pyinstaller/macApp_srm1d.spec
echo "Built $ROOT/dist/openMotor-srm1d.app"

STAGE="$ROOT/build/dmg-stage"
DMG="$ROOT/dist/openMotor-srm1d-$VERSION-macos-arm64.dmg"
rm -rf "$STAGE"
mkdir -p "$STAGE"
ditto dist/openMotor-srm1d.app "$STAGE/openMotor-srm1d.app"
ln -s /Applications "$STAGE/Applications"
cp installers/srm1d_preview_readme.txt "$STAGE/README.txt"
hdiutil create -volname "openMotor srm_1d $VERSION" -srcfolder "$STAGE" -ov -format UDZO "$DMG"
echo "Built $DMG"
