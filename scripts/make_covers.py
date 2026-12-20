"""Generate the sample cover images (abstract gradients, no text) at the right or deliberately wrong size."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent / "sample_data"

COVERS = {
    "clean_ep/cover.jpg": ((3000, 3000), (31, 58, 96), (214, 170, 120)),
    "messy_album/cover.png": ((1000, 960), (90, 30, 40), (230, 200, 160)),  # too small AND not square
    "single/cover.jpg": ((3000, 3000), (20, 70, 60), (200, 215, 190)),
}


def make(size, top, bottom) -> Image.Image:
    w, h = size
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        draw.line([(0, y), (w, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    r = min(w, h) // 4
    draw.ellipse([w // 2 - r, h // 2 - r, w // 2 + r, h // 2 + r], outline=(245, 240, 230), width=max(4, r // 20))
    return img


if __name__ == "__main__":
    for rel, (size, top, bottom) in COVERS.items():
        make(size, top, bottom).save(ROOT / rel, quality=85)
        print(f"wrote {rel} {size[0]}x{size[1]}")
