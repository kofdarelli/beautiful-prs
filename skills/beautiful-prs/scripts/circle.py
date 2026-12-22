# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow>=10"]
# ///
"""Find what changed between two screenshots, circle it in red, and crop both the same way.

    python circle.py BEFORE AFTER --out DIR           find the changes and circle them
    python circle.py BEFORE AFTER --out DIR --no-circle      crop and hide only
    python circle.py ONE --out DIR --circle X0 Y0 X1 Y1      mark a single shot by hand

Writes DIR/before.png and DIR/after.png (or DIR/<name>.png for a single shot) and prints where
each circle went. All coordinates are pixels in the original screenshots.

  --circle X0 Y0 X1 Y1   use this box instead of searching (repeatable, both images)
  --hide   X0 Y0 X1 Y1   paint over private data (repeatable, both images)
  --ignore X0 Y0 X1 Y1   don't search here: clocks, avatars, ads (repeatable)
  --crop   X0 Y0 X1 Y1   crop to this box instead of choosing one
  --full                 don't crop

Exit codes: 0 done, 2 bad input, 3 no difference found, 4 too much changed to circle.
"""
import argparse
import io
import sys
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:
    sys.exit("circle.py needs Pillow: run it with `uv run circle.py ...`, or `pip install pillow`.")

RED = (229, 36, 42)
CELL = 4            # the search works on 4x4 px cells: ignores specks, stays fast on big shots
THRESHOLD = 24      # per-pixel difference (0-255) that counts as a change
JOIN = 20           # changes closer than this many px share one circle
MAX_CIRCLES = 5     # more than this and circles stop pointing at anything
MAX_AREA = 0.30     # one change bigger than this share of the shot needs no circle


def die(code, message):
    print(message, file=sys.stderr)
    sys.exit(code)


def load(path):
    try:
        image = Image.open(path).convert("RGBA")
    except OSError as error:
        die(2, f"Can't open {path}: {error}")
    flat = Image.new("RGBA", image.size, "white")
    flat.alpha_composite(image)
    return flat.convert("RGB")


def pad_to(image, size):
    if image.size == size:
        return image
    canvas = Image.new("RGB", size, "white")
    canvas.paste(image, (0, 0))
    return canvas


def gap(a, b):
    """Pixels between two boxes along the axis where they are furthest apart."""
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3], 0)


def union(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def merge(boxes, distance):
    boxes = list(boxes)
    merged = True
    while merged:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                if gap(boxes[i], boxes[j]) <= distance:
                    boxes[i] = union((boxes[i], boxes.pop(j)))
                    merged = True
                    break
            if merged:
                break
    return boxes


def find_changes(before, after, ignore=()):
    """Boxes around every region that differs, top to bottom."""
    red, green, blue = ImageChops.difference(before, after).split()
    diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    mask = diff.point(lambda v: 255 if v > THRESHOLD else 0)
    draw = ImageDraw.Draw(mask)
    for box in ignore:
        draw.rectangle(box, fill=0)

    width, height = before.size
    small = mask.resize((-(-width // CELL), -(-height // CELL)), Image.Resampling.BOX,
                        box=(0, 0, width, height))
    cells = small.point(lambda v: 255 if v >= 16 else 0)
    # Growing each changed cell first makes the letters of one word a single region.
    grow = JOIN // CELL // 2
    grown = cells.filter(ImageFilter.MaxFilter(2 * grow + 1))

    boxes = []
    while True:
        found = grown.getbbox()
        if not found:
            break
        row = grown.crop((0, found[1], grown.width, found[1] + 1))
        seed = (row.getbbox()[0], found[1])
        ImageDraw.floodfill(grown, seed, 128)
        region = grown.point(lambda v: 255 if v == 128 else 0)
        exact = ImageChops.multiply(cells, region).getbbox()
        if exact:
            sx, sy = width / small.width, height / small.height
            boxes.append((int(exact[0] * sx), int(exact[1] * sy),
                          min(width, int(exact[2] * sx + 0.999)),
                          min(height, int(exact[3] * sy + 0.999))))
        grown = grown.point(lambda v: 0 if v == 128 else v)
        if len(boxes) > 200:
            break
    return sorted(merge(boxes, JOIN), key=lambda b: (b[1], b[0]))


def draw_circles(image, boxes):
    """Red ellipses that ring what changed without touching it, with a white edge for dark pages."""
    out = image.convert("RGBA")
    line = max(3, round(min(image.width, 1600) / 320))
    edge = 2
    for x0, y0, x1, y1 in boxes:
        # An ellipse clears a box's corners exactly at sqrt(2) times its size. For a long thin
        # box that is far too wide, so cap the sides and let the height make up for it.
        air = line * 2
        half_w, half_h = (x1 - x0) / 2 + air, (y1 - y0) / 2 + air
        a = half_w + min(half_w * 0.42, 26)
        b = half_h / (1 - (half_w / a) ** 2) ** 0.5
        a, b = a + line + edge * 2, b + line + edge * 2     # room for the ring itself
        # Draw at 3x on a patch just big enough for this ring, then shrink it for smooth edges.
        left, top = int((x0 + x1) / 2 - a) - 2, int((y0 + y1) / 2 - b) - 2
        cx, cy = (x0 + x1) / 2 - left, (y0 + y1) / 2 - top
        size = (int(cx + a) + 3, int(cy + b) + 3)
        patch = Image.new("RGBA", (size[0] * 3, size[1] * 3), RED + (0,))
        draw = ImageDraw.Draw(patch)
        for colour, inset, thick in (((255, 255, 255, 220), 0, line + edge * 2), (RED + (255,), edge, line)):
            draw.ellipse([(cx - a + inset) * 3, (cy - b + inset) * 3, (cx + a - inset) * 3, (cy + b - inset) * 3],
                         outline=colour, width=thick * 3)
        patch = patch.resize(size, Image.Resampling.LANCZOS)
        layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
        layer.paste(patch, (left, top))
        out.alpha_composite(layer)
    return out.convert("RGB")


def choose_crop(boxes, size):
    """The changes plus enough of the page to recognise where they are."""
    width, height = size
    x0, y0, x1, y1 = union(boxes)
    # Labels often sit far to the side of the value that changed, so only trim very wide shots.
    want_w = width if width <= 1600 else min(width, max(x1 - x0 + 320, 1200))
    # A shot of about one window stays whole, so its heading still says which page this is.
    want_h = height if height <= want_w * 0.8 else max(y1 - y0 + 200, int(want_w * 0.6))
    want_h = min(height, want_h)
    left = min(max(0, (x0 + x1 - want_w) // 2), width - want_w)
    top = min(max(0, (y0 + y1 - want_h) // 2), height - want_h)
    return (left, top, left + want_w, top + want_h)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # a folder name the console can't print is no reason to stop
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before")
    parser.add_argument("after", nargs="?")
    parser.add_argument("--out", required=True)
    for name in ("circle", "hide", "ignore"):
        parser.add_argument(f"--{name}", nargs=4, type=int, action="append", default=[],
                            metavar=("X0", "Y0", "X1", "Y1"))
    parser.add_argument("--crop", nargs=4, type=int, metavar=("X0", "Y0", "X1", "Y1"))
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--no-circle", action="store_true")
    args = parser.parse_args(argv)
    for box in args.circle + args.hide + args.ignore + ([args.crop] if args.crop else []):
        if box[0] >= box[2] or box[1] >= box[3]:
            die(2, f"Bad box {box}: it must be left, top, right, bottom.")

    paths = [args.before] + ([args.after] if args.after else [])
    images = [load(p) for p in paths]
    if len(images) == 2:
        if images[0].width != images[1].width:
            die(2, f"The shots have different widths ({images[0].width} and {images[1].width} px). "
                   "Take both at the same window size.")
        size = (images[0].width, max(i.height for i in images))
        images = [pad_to(i, size) for i in images]
    size = images[0].size
    for image in images:
        for box in args.hide:
            ImageDraw.Draw(image).rectangle(box, fill=(190, 194, 200))

    boxes = [tuple(b) for b in args.circle]
    if not boxes and not args.no_circle:
        if len(images) == 1:
            die(2, "One screenshot has nothing to compare with: pass --circle or --no-circle.")
        boxes = find_changes(*images, ignore=args.ignore)
        if not boxes:
            die(3, "No difference found. Check that the After shot really shows the change.")
        area = max((b[2] - b[0]) * (b[3] - b[1]) for b in boxes) / (size[0] * size[1])
        if len(boxes) > MAX_CIRCLES or area > MAX_AREA:
            die(4, f"{len(boxes)} region(s) changed, the largest covering {area:.0%} of the shot. "
                   "If the change is obvious, use --no-circle. If something pushed the page down, "
                   "point at the cause with --circle.")

    crop = None
    if args.crop:
        crop = tuple(args.crop)
    elif boxes and not args.full:
        crop = choose_crop(boxes, size)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    names = ["before", "after"] if len(images) == 2 else [Path(args.before).stem]
    for name, image in zip(names, images):
        target = out / f"{name}.png"
        if target.resolve() in [Path(p).resolve() for p in paths]:
            die(2, f"{target} is one of the originals. Choose another --out folder.")
        image = draw_circles(image, [] if args.no_circle else boxes)
        if crop:
            image = image.crop(crop)
        data = io.BytesIO()
        image.save(data, "PNG", optimize=True)
        target.write_bytes(data.getvalue())
        print(f"{target}  {image.width}x{image.height}")
    for box in boxes:
        print("circled", *box)


if __name__ == "__main__":
    main()
