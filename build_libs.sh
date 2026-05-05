#!/bin/bash
# build_libs.sh — сборка .dylib на macOS
# Запуск: bash build_libs.sh

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LIBS_DIR="$SCRIPT_DIR/libs"
BUILD_DIR="$SCRIPT_DIR/build"

mkdir -p "$BUILD_DIR"

echo "=== Сборка libmenu.dylib ==="
clang -shared -fPIC \
    -o "$BUILD_DIR/libmenu.dylib" \
    "$LIBS_DIR/menu_lib.c"

echo "=== Сборка libauth.dylib ==="
clang -shared -fPIC \
    -o "$BUILD_DIR/libauth.dylib" \
    "$LIBS_DIR/auth_lib.c"

echo "=== Готово. Файлы в папке build/ ==="
ls -lh "$BUILD_DIR"
