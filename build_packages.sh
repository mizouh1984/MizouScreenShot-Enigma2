#!/usr/bin/env bash
set -euo pipefail

PLUGIN_NAME="MizouScreenShot"
PKG_NAME="enigma2-plugin-extensions-mizouscreenshot"
VERSION="1.0.5"
OUT_DIR="dist"

rm -rf build_tmp "$OUT_DIR"
mkdir -p "$OUT_DIR"

build_pkg() {
  local FMT="$1"
  local CTRL_SRC="$2"
  local WORK="build_tmp/${FMT}"
  mkdir -p "${WORK}/data/usr/lib/enigma2/python/Plugins/Extensions/${PLUGIN_NAME}"
  mkdir -p "${WORK}/control"

  cp -r "src/Plugins/Extensions/${PLUGIN_NAME}/"* "${WORK}/data/usr/lib/enigma2/python/Plugins/Extensions/${PLUGIN_NAME}/"
  cp "${CTRL_SRC}/"* "${WORK}/control/"
  chmod 0755 "${WORK}/control/postinst" "${WORK}/control/prerm"

  printf "2.0\n" > "${WORK}/debian-binary"
  tar --owner=0 --group=0 -czf "${WORK}/control.tar.gz" -C "${WORK}/control" .
  tar --owner=0 --group=0 -czf "${WORK}/data.tar.gz" -C "${WORK}/data" .

  (cd "${WORK}" && ar -r "../../${OUT_DIR}/${PKG_NAME}_${VERSION}_all.${FMT}" debian-binary control.tar.gz data.tar.gz)
}

build_pkg "ipk" "CONTROL"
build_pkg "deb" "DEBIAN"
rm -rf build_tmp
ls -lh "$OUT_DIR"
