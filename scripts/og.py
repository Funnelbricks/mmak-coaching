"""Maakt img/og.jpg (1200x630) uit img/zee-portret-1.webp.

Eenmalig draaien, buiten de stdlib-build om:

    uv run --with pillow python scripts/og.py
"""
import pathlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRON = ROOT / "img" / "zee-portret-1.webp"
DOEL = ROOT / "img" / "og.jpg"
B, H = 1200, 630
TOP = 165  # band onder de lucht, zodat gezicht en bovenlijf in beeld staan

im = Image.open(BRON).convert("RGB")
schaal = B / im.width
im = im.resize((B, round(im.height * schaal)), Image.LANCZOS)
im = im.crop((0, TOP, B, TOP + H))
im.save(DOEL, "JPEG", quality=84, optimize=True, progressive=True)
print(f"{DOEL.relative_to(ROOT)} {im.size} {DOEL.stat().st_size // 1024} kB")
