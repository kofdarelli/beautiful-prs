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
import difflib
import io
import math
import sys
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:
    sys.exit("circle.py needs the Pillow package for Python.")

RED = (229, 36, 42)
CELL = 4            # the search works on 4x4 px cells: ignores specks, stays fast on big shots
THRESHOLD = 24      # per-pixel difference (0-255) that counts as a change
JOIN = 20           # changes closer than this many px share one circle
MAX_CIRCLES = 5     # more than this and circles stop pointing at anything
MAX_AREA = 0.30     # one change bigger than this share of the shot needs no circle
SQUARE = 4          # ring shape: 2 is an ellipse, higher is squarer and hugs wide boxes better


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


def covered(boxes):
    return sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in boxes)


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


def find_changes(before, after):
    """Boxes around every region that differs, top to bottom."""
    red, green, blue = ImageChops.difference(before, after).split()
    diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    mask = diff.point(lambda v: 255 if v > THRESHOLD else 0)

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


def row_runs(image):
    """Neighbouring rows with the same pixels, as (pixels, first row, last row + 1)."""
    data, stride, runs = image.tobytes(), image.width * 3, []
    for y in range(image.height):
        row = data[y * stride:(y + 1) * stride]
        if runs and runs[-1][0] == row:
            runs[-1][2] = y + 1
        else:
            runs.append([row, y, y + 1])
    return runs


def find_moved_changes(before, after):
    """When something pushed the page down, line the rows up again and find what really changed.

    Returns the boxes for each shot, or None if nothing moved."""
    old, new = row_runs(before), row_runs(after)
    if max(len(old), len(new)) > 5000:
        return None
    matcher = difflib.SequenceMatcher(None, [r[0] for r in old], [r[0] for r in new], autojunk=False)
    boxes, moved = ([], []), 0
    for kind, i1, i2, j1, j2 in matcher.get_opcodes():
        if kind == "equal":
            for a, b in zip(old[i1:i2], new[j1:j2]):
                if a[1] != b[1] and a[0] != a[0][:3] * before.width:
                    moved += a[2] - a[1]
            continue
        parts = [image.crop((0, runs[k1][1], image.width, runs[k2 - 1][2])) if k2 > k1 else None
                 for image, runs, k1, k2 in ((before, old, i1, i2), (after, new, j1, j2))]
        starts = [old[i1][1] if i2 > i1 else 0, new[j1][1] if j2 > j1 else 0]
        if parts[0] and parts[1] and parts[0].size == parts[1].size:
            found = [find_changes(*parts)] * 2
        else:       # different heights: everything in this block that isn't background
            found = [find_changes(p, p.crop((0, 0, 1, p.height)).resize(p.size)) if p else []
                     for p in parts]
        for side, top, new_boxes in zip(boxes, starts, found):
            side += [(x0, y0 + top, x1, y1 + top) for x0, y0, x1, y1 in new_boxes]
    if moved < 8 or not any(boxes):
        return None
    return [sorted(merge(side, JOIN), key=lambda b: (b[1], b[0])) for side in boxes]


def whole_phrase(box, images):
    """Widen a box to the end of the text it sits in, so the ring never cuts through a word."""
    x0, y0, x1, y1 = box
    height, width = y1 - y0, images[0].width
    used = [False] * width
    for image in images:
        columns = image.crop((0, y0, width, y1)).transpose(Image.Transpose.TRANSPOSE).tobytes()
        last = None
        for x in range(width):
            column = columns[x * height * 3:(x + 1) * height * 3]
            used[x] = used[x] or column != column[:3] * height or (last is not None and column != last)
            last = column
    reach = round(height * 1.5)                 # more than a space, less than a gap between columns
    left, right = x0, x1
    while (near := next((x for x in range(left - 1, max(-1, left - reach), -1) if used[x]), None)) is not None:
        left = near
    while (near := next((x for x in range(right, min(width, right + reach)) if used[x]), None)) is not None:
        right = near + 1
    grown = (right - left) - (x1 - x0)
    return (left, y0, right, y1) if grown <= max(12 * height, 240) else box     # not a whole paragraph


def ring_size(box, line):
    """Half the width and height of the ring's outer edge. It clears the corners of the box."""
    x0, y0, x1, y1 = box
    half_w, half_h = (x1 - x0) / 2 + line, (y1 - y0) / 2 + line
    # As little room as will do, and more at the sides: other lines are close above and below.
    low, high = 0, max(half_w, half_h)
    for _ in range(20):
        room = (low + high) / 2
        inside = (half_w / (half_w + 2 * room)) ** SQUARE + (half_h / (half_h + room)) ** SQUARE < 1
        low, high = (low, room) if inside else (room, high)
    return half_w + 2 * high + line + 4, half_h + high + line + 4


def line_width(image):
    return max(3, round(min(image.width, 1600) / 320))


def tidy(boxes, images):
    """Whole phrases, and one ring where two would touch."""
    line = line_width(images[0])
    boxes = [whole_phrase(b, images) for b in boxes]

    def touch(p, q):
        (pa, pb), (qa, qb) = ring_size(p, line), ring_size(q, line)
        return (abs((p[0] + p[2]) - (q[0] + q[2])) / 2 < pa + qa and
                abs((p[1] + p[3]) - (q[1] + q[3])) / 2 < pb + qb)

    i = 0
    while i < len(boxes):
        other = next((j for j in range(len(boxes)) if j != i and touch(boxes[i], boxes[j])), None)
        if other is None:
            i += 1
        else:
            pair = union((boxes[i], boxes[other]))
            boxes = [b for k, b in enumerate(boxes) if k not in (i, other)] + [pair]
            i = 0
    return sorted(boxes, key=lambda b: (b[1], b[0]))


def draw_circles(image, boxes):
    """Red rings around what changed, without touching it, with a white edge for dark pages."""
    out = image.convert("RGBA")
    line, edge = line_width(image), 2
    for box in boxes:
        a, b = ring_size(box, line)
        # Draw at 3x on a patch just big enough for this ring, then shrink it for smooth edges.
        mid_x, mid_y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        left, top = int(mid_x - a) - 2, int(mid_y - b) - 2
        cx, cy = mid_x - left, mid_y - top
        size = (int(cx + a) + 3, int(cy + b) + 3)
        patch = Image.new("RGBA", (size[0] * 3, size[1] * 3), RED + (0,))
        draw = ImageDraw.Draw(patch)
        for colour, inset in (((255, 255, 255, 220), 0), (RED + (255,), edge),
                              ((255, 255, 255, 220), edge + line), (RED + (0,), edge * 2 + line)):
            points = []
            for step in range(360):
                angle = math.radians(step)
                x, y = math.cos(angle), math.sin(angle)
                points.append(((cx + math.copysign(abs(x) ** (2 / SQUARE), x) * (a - inset)) * 3,
                               (cy + math.copysign(abs(y) ** (2 / SQUARE), y) * (b - inset)) * 3))
            draw.polygon(points, fill=colour)
        patch = patch.resize(size, Image.Resampling.LANCZOS)
        layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
        layer.paste(patch, (left, top))
        out.alpha_composite(layer)
    return out.convert("RGB")


def filled(image):
    """Width and height without the empty space at the right and bottom, where nothing varies."""
    def end(picture):
        data, stride = picture.tobytes(), picture.width * 3
        last = data[-stride:]
        y = picture.height
        while y > 1 and data[(y - 1) * stride:y * stride] == last:
            y -= 1
        return y
    return end(image.transpose(Image.Transpose.TRANSPOSE)), end(image)


def trim(crop, images):
    """Cut a large empty right or bottom side: GitHub shows the shots small, so text gets bigger."""
    left, top, right, bottom = crop
    sizes = [filled(image.crop(crop)) for image in images]
    want_w = max(max(w for w, _ in sizes) + 60, 800)
    want_h = max(max(h for _, h in sizes) + 60, 400)
    if want_w < (right - left) * 0.75:
        right = left + want_w
    if want_h < (bottom - top) * 0.75:
        bottom = top + want_h
    return left, top, right, bottom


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

    marks = [[tuple(b) for b in args.circle]] * len(images)      # the boxes for each shot
    if not args.circle and not args.no_circle:
        if len(images) == 1:
            die(2, "One screenshot has nothing to compare with: pass --circle or --no-circle.")
        compare = [image.copy() for image in images]
        for box in args.ignore:
            for image in compare:
                ImageDraw.Draw(image).rectangle(box, fill="white")
        same = find_changes(*compare)
        if not same:
            die(3, "No difference found. Check that the After shot really shows the change.")
        apart = find_moved_changes(*compare)
        # Repeated rows can look as if they moved, so it has to leave clearly less to circle.
        if apart and max(map(covered, apart)) > 0.8 * covered(same):
            apart = None
        marks = [tidy(side, [image]) for side, image in zip(apart, compare)] if apart else [
            tidy(same, compare)] * 2
        area = max((b[2] - b[0]) * (b[3] - b[1]) for side in marks for b in side) / (size[0] * size[1])
        count = max(map(len, marks))
        if count > MAX_CIRCLES or area > MAX_AREA:
            die(4, f"{count} region(s) changed, the largest covering {area:.0%} of the shot. "
                   "If the change is obvious, use --no-circle. If something pushed the page down, "
                   "point at the cause with --circle.")
    boxes = sorted(set(marks[0] + marks[-1]), key=lambda b: (b[1], b[0]))

    crop = None
    if args.crop:
        crop = tuple(args.crop)
    elif boxes and not args.full:
        used = trim((0, 0) + size, images)[2:]
        crop = trim(choose_crop(boxes, used), images)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    names = ["before", "after"] if len(images) == 2 else [Path(args.before).stem]
    for name, image, mine in zip(names, images, marks):
        target = out / f"{name}.png"
        if target.resolve() in [Path(p).resolve() for p in paths]:
            die(2, f"{target} is one of the originals. Choose another --out folder.")
        image = draw_circles(image, [] if args.no_circle else mine)
        if crop:
            image = image.crop(crop)
        data = io.BytesIO()
        image.save(data, "PNG", optimize=True)
        target.write_bytes(data.getvalue())
        print(f"{target}  {image.width}x{image.height}")
    if marks[0] == marks[-1]:
        for box in boxes:
            print("circled", *box)
    else:
        for name, side in zip(names, marks):
            for box in side:
                print("circled", *box, f"in {name}")


if __name__ == "__main__":
    main()
