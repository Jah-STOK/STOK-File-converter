$ErrorActionPreference = 'Stop'
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --windowed --onedir --name STOK-File-Converter --collect-all pillow_heif --collect-all cairosvg --collect-all fitz app.py
if (-not (Test-Path 'dist/STOK-File-Converter/STOK-File-Converter.exe')) { throw 'Windows build failed' }
Write-Host 'Windows app: dist/STOK-File-Converter/STOK-File-Converter.exe'
