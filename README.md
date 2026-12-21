# STOK File Converter

Lokal desktop-app til Windows og macOS. Ingen cloud-upload. Originalfiler overskrives aldrig.

## Start appen
1. Installer Python 3.11 eller 3.12 (med Tkinter).
2. Åbn Terminal / PowerShell i denne mappe.
3. Kør `python -m pip install -r requirements.txt` (på Mac eventuelt `python3`).
4. Kør `python app.py` (på Mac eventuelt `python3 app.py`).

Internet kræves kun ved første installation af afhængigheder. Efter installation kører selve konverteringen offline.

## Understøttelse
- Billeder: JPG, PNG, WebP, TIFF, BMP, GIF, HEIC/HEIF → JPG, PNG, WebP, TIFF, BMP, PDF.
- PDF → JPG, PNG, WebP, TIFF, BMP (én fil per side); PDF → PDF laver en kopi.
- SVG → PNG, JPG, WebP, TIFF, BMP, PDF; SVG → SVG laver en kopi.
- Dokumenter: DOC, DOCX, ODT, RTF, TXT, PPT, PPTX, ODP, XLS, XLSX, ODS → PDF, DOCX, ODT, TXT, PPTX eller XLSX, hvor LibreOffice understøtter kombinationen.
- Office-filer kræver LibreOffice installeret lokalt, og at `libreoffice`/`soffice` findes i PATH.
- Rasterbilleder kan ikke blive til ægte redigerbar SVG. Scannede PDF'er OCR-behandles ikke. Animation og fler-siders PDF til billedformat opdeles i separate filer.
- Farveprofiler, transparens, metadata og layout kan ændres ved formatkonvertering. Kontrollér trykfiler manuelt.

## Byg selvstændigt program
På hver platform (byg Windows på Windows og Mac på Mac):

`python -m PyInstaller --noconfirm --windowed --name "STOK File Converter" --collect-all pillow_heif --collect-all cairosvg app.py`

Output findes i `dist/`. PyInstaller bygger ikke en Windows-exe på Mac eller omvendt. På macOS kan CairoSVG kræve systembiblioteker (Cairo); se CairoSVG's installationsvejledning. Test HEIC og SVG på målmaskinen før udrulning. For signeret distribution kræves passende Apple Developer ID / Windows code signing. IT bør godkende installation og pakning.

## Sikkerhed og drift
- Vælg helst en separat outputmappe. Filer får unikke navne, hvis de findes i forvejen.
- Ingen filer sendes til nettet, og originalfiler ændres ikke.
- Åbn kun betroede filer. Store PDF'er og billeder kan bruge meget RAM.
- Ingen automatisk opdatering, telemetry eller cloud-synkronisering.

## Automatiske builds til begge platforme (GitHub Actions)

1. Opret et **privat GitHub-repository** til STOK File Converter (IT-godkendt).
2. Upload **indholdet af denne mappe** til roden af repository'et, inklusive `.github/workflows/build-installers.yml`.
3. Åbn fanen **Actions** → **Build STOK File Converter** → **Run workflow**.
4. Download de to artifacts fra den færdige kørsel: **STOK-File-Converter-Windows** og **STOK-File-Converter-Mac**.
5. Pak Windows ZIP ud og start `STOK-File-Converter.exe`. Pak Mac ZIP ud og flyt `.app` til Programmer.

**Bemærk:** Disse er selvstændige app-pakker, ikke en MSI/PKG-installationsguide. Windows og macOS kan vise sikkerhedsadvarsler, fordi builds ikke er signeret. IT bør signere/notarisere dem før bred distribution. LibreOffice installeres separat, hvis Office-dokumentkonvertering ønskes. Mac-bundling af Cairo skal afprøves på en ren Mac.
