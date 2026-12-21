#!/bin/sh
set -eu
python3 -m pip install -r requirements.txt
python3 -m PyInstaller --noconfirm --clean --windowed --name STOK-File-Converter --collect-all pillow_heif --collect-all cairosvg --collect-all fitz app.py
test -d 'dist/STOK-File-Converter.app'
echo 'Mac app: dist/STOK-File-Converter.app'
