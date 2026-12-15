"""Meet de kleurverdeling van de volledige desktopafdrukken (run 4, docs/run4.md).

Eerst de afdrukken maken, daarna meten:

    python -m http.server 8777
    node scripts/shots.mjs http://localhost:8777/ .shots
    uv run --with pillow python scripts/palette.py [map] [pagina ...]

Elke pixel gaat naar zwart, blauw, rood of overig. Foto's tellen mee als overig:
uitsluiten kan niet, dus de cijfers zijn ruw en alleen onderling vergelijkbaar.
"""
import pathlib
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".shots"
PAGINAS = sys.argv[2:] or ["index", "coaching", "mijn-verhaal"]

# De drie merkkleuren. De drempels vangen ook de tinten (hover, 6-16% witsluiers, gradienten).
ZWART = (11, 9, 10)
BLAUW = (179, 225, 242)
ROOD = (230, 0, 35)


def soort(r, g, b):
    """Welke merkkleur ligt het dichtst bij deze pixel? None = foto of iets anders."""
    if r <= 60 and g <= 60 and b <= 60:
        return "zwart"  # Raven Black plus de lichte sluiers erop
    if b >= 150 and b - r >= 25 and g >= 120 and abs(g - b) <= 60 and r <= 235:
        return "blauw"  # Powder Blue en de donkere tinten daarvan
    if r >= 110 and g <= 90 and b <= 100 and r - g >= 70 and r - b >= 55:
        return "rood"  # Poppy Red, hover en de 30-42% tinten
    return "overig"


def meet(pad):
    im = Image.open(pad).convert("RGB")
    # Verkleinen houdt de verhoudingen heel en scheelt tijd op afdrukken van 1440x12000.
    schaal = max(1, im.width // 480)
    if schaal > 1:
        im = im.resize((im.width // schaal, im.height // schaal), Image.NEAREST)
    telling = {"zwart": 0, "blauw": 0, "rood": 0, "overig": 0}
    ruw = im.tobytes()
    for i in range(0, len(ruw), 3):
        telling[soort(ruw[i], ruw[i + 1], ruw[i + 2])] += 1
    totaal = sum(telling.values())
    return im.size, {k: 100 * v / totaal for k, v in telling.items()}


def main():
    print(f"{'pagina':<24}{'zwart':>8}{'blauw':>8}{'rood':>8}{'overig':>8}   afdruk")
    gemist = []
    for slug in PAGINAS:
        pad = SHOTS / f"{slug.replace('/', '-')}-desk.png"
        if not pad.exists():
            gemist.append(str(pad))
            continue
        (w, h), p = meet(pad)
        print(f"{slug:<24}{p['zwart']:7.1f}%{p['blauw']:7.1f}%{p['rood']:7.1f}%{p['overig']:7.1f}%"
              f"   {w}x{h} (geschaald)")
    for g in gemist:
        print(f"ontbreekt: {g}")
    if gemist:
        sys.exit(1)


if __name__ == "__main__":
    main()
