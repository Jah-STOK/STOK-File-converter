"""Offline conversion engine. Never modifies input files."""
from pathlib import Path
import io
import shutil
import subprocess
import tempfile

IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff', '.bmp', '.gif', '.heic', '.heif'}
DOC_EXT = {'.doc', '.docx', '.odt', '.rtf', '.txt', '.ppt', '.pptx', '.odp', '.xls', '.xlsx', '.ods'}
INPUT_EXT = IMAGE_EXT | DOC_EXT | {'.pdf', '.svg'}
TARGETS = ('JPG', 'PNG', 'WEBP', 'TIFF', 'BMP', 'PDF', 'SVG', 'DOCX', 'ODT', 'TXT', 'PPTX', 'XLSX')


def _pillow():
    from PIL import Image
    try:
        from pillow_heif import register_heif_opener
        register_heif_opener()
    except ImportError:
        pass
    return Image


def _unique_path(directory, stem, suffix):
    path = directory / (stem + suffix)
    i = 2
    while path.exists():
        path = directory / f'{stem}_converted_{i}{suffix}'
        i += 1
    return path


def _raster_pages(src, dpi):
    Image = _pillow()
    ext = src.suffix.lower()
    if ext == '.pdf':
        import fitz
        with fitz.open(str(src)) as doc:
            for index, page in enumerate(doc):
                pix = page.get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72), alpha=False)
                yield index + 1, Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    elif ext == '.svg':
        import cairosvg
        data = cairosvg.svg2png(url=str(src), dpi=dpi)
        with Image.open(io.BytesIO(data)) as image:
            yield 1, image.copy()
    else:
        with Image.open(src) as image:
            frames = getattr(image, 'n_frames', 1)
            for i in range(frames):
                image.seek(i)
                yield i + 1, image.copy()


def _save_image(image, dest, fmt, quality):
    Image = _pillow()
    if fmt in ('JPG', 'BMP'):
        if image.mode in ('RGBA', 'LA') or 'transparency' in image.info:
            rgba = image.convert('RGBA')
            bg = Image.new('RGB', rgba.size, 'white')
            bg.paste(rgba, mask=rgba.getchannel('A'))
            image = bg
        else:
            image = image.convert('RGB')
    if fmt == 'WEBP':
        image.save(dest, 'WEBP', quality=quality, method=4)
    elif fmt == 'JPG':
        image.save(dest, 'JPEG', quality=quality, optimize=True)
    elif fmt == 'TIFF':
        image.save(dest, 'TIFF', compression='tiff_lzw')
    else:
        image.save(dest, fmt)


def _office_convert(src, target, output_dir):
    exe = shutil.which('libreoffice') or shutil.which('soffice')
    if not exe and Path('/Applications/LibreOffice.app/Contents/MacOS/soffice').exists():
        exe = '/Applications/LibreOffice.app/Contents/MacOS/soffice'
    if not exe:
        raise RuntimeError('LibreOffice er nødvendig for dokumentkonvertering. Installer LibreOffice først.')
    with tempfile.TemporaryDirectory(prefix='stok_lo_') as tmp:
        profile = (Path(tmp) / 'profile').as_uri()
        stage = Path(tmp) / 'output'
        stage.mkdir()
        result = subprocess.run([exe, '-env:UserInstallation=' + profile, '--headless', '--convert-to', target.lower(), '--outdir', str(stage), str(src)], capture_output=True, text=True, timeout=180)
        candidates = list(stage.glob('*'))
        if result.returncode != 0 or not candidates:
            raise RuntimeError((result.stderr or result.stdout or 'LibreOffice kunne ikke konvertere filen.').strip()[:400])
        converted = next((p for p in candidates if p.suffix.lower() == '.' + target.lower()), None)
        if converted is None:
            raise RuntimeError('LibreOffice understøtter ikke den valgte kombination.')
        dest = _unique_path(output_dir, src.stem, '.' + target.lower())
        shutil.move(str(converted), str(dest))
        return [dest]


def convert(src, target, output_dir, quality=92, dpi=150):
    src = Path(src).resolve()
    output_dir = Path(output_dir).resolve()
    target = target.upper()
    if not src.is_file() or src.suffix.lower() not in INPUT_EXT:
        raise ValueError('Ukendt eller manglende inputfil.')
    if target not in TARGETS:
        raise ValueError('Ukendt outputformat.')
    output_dir.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower()
    if ext in DOC_EXT:
        if target not in ('PDF', 'DOCX', 'ODT', 'TXT', 'PPTX', 'XLSX'):
            raise ValueError('Dokumenter skal først konverteres til PDF før billedformat.')
        return _office_convert(src, target, output_dir)
    if target in ('DOCX', 'ODT', 'TXT', 'PPTX', 'XLSX'):
        raise ValueError('Billeder/PDF kan ikke automatisk gøres til redigerbare Office-dokumenter.')
    if target == 'SVG':
        if ext != '.svg':
            raise ValueError('Rasterbilleder kan ikke blive til ægte vektorgrafik ved konvertering.')
        dest = _unique_path(output_dir, src.stem, '.svg')
        shutil.copy2(src, dest)
        return [dest]
    if target == 'PDF' and ext == '.pdf':
        dest = _unique_path(output_dir, src.stem, '.pdf')
        shutil.copy2(src, dest)
        return [dest]
    if target == 'PDF' and ext == '.svg':
        import cairosvg
        dest = _unique_path(output_dir, src.stem, '.pdf')
        cairosvg.svg2pdf(url=str(src), write_to=str(dest))
        return [dest]
    if target == 'PDF':
        from PIL import Image
        pages = []
        try:
            for _, image in _raster_pages(src, dpi):
                if image.mode == 'RGBA' or 'transparency' in image.info:
                    rgba = image.convert('RGBA')
                    bg = Image.new('RGB', rgba.size, 'white')
                    bg.paste(rgba, mask=rgba.getchannel('A'))
                    image = bg
                else:
                    image = image.convert('RGB')
                pages.append(image)
            if not pages:
                raise ValueError('Filen indeholder ingen sider.')
            dest = _unique_path(output_dir, src.stem, '.pdf')
            pages[0].save(dest, 'PDF', save_all=True, append_images=pages[1:], resolution=dpi)
            return [dest]
        finally:
            for page in pages:
                page.close()
    results = []
    suffix = {'JPG': '.jpg', 'PNG': '.png', 'WEBP': '.webp', 'TIFF': '.tiff', 'BMP': '.bmp'}[target]
    for number, image in _raster_pages(src, dpi):
        try:
            # PDF and multi-frame files produce separate numbered pages.
            name = src.stem + (f'_side_{number:03}' if ext == '.pdf' or number > 1 else '')
            dest = _unique_path(output_dir, name, suffix)
            _save_image(image, dest, target, quality)
            results.append(dest)
        finally:
            image.close()
    return results
