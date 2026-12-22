"""python -m unittest discover tests   (needs Pillow)"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/beautiful-prs/scripts"))
import circle  # noqa: E402


class Result:
    """Runs circle.py's command line in this process: much faster than starting Python each time."""

    def __init__(self, *args):
        out, err = io.StringIO(), io.StringIO()
        self.returncode = 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                circle.main([str(a) for a in args])
            except SystemExit as stop:
                self.returncode = stop.code
        self.stdout, self.stderr = out.getvalue(), err.getvalue()


def page(*marks, size=(1000, 700), shift=0):
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    for row in range(10):
        draw.rectangle((40, 40 + row * 60 + shift, 700, 60 + row * 60 + shift), fill=(90, 100, 110))
    for box in marks:
        draw.rectangle(box, fill=(20, 90, 200))
    return image


class CircleTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def run_on(self, before, after, *options):
        before.save(self.dir / "a.png")
        after.save(self.dir / "b.png")
        return Result(self.dir / "a.png", self.dir / "b.png", "--out", self.dir / "out", *options)

    def circles(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return [tuple(map(int, line.split()[1:])) for line in result.stdout.splitlines()
                if line.startswith("circled")]

    def out(self, name):
        with Image.open(self.dir / "out" / f"{name}.png") as image:
            return image.copy()

    def test_finds_a_small_change(self):
        (box,) = self.circles(self.run_on(page(), page((800, 300, 860, 320))))
        for got, want in zip(box, (800, 300, 861, 321)):
            self.assertAlmostEqual(got, want, delta=4)

    def test_letters_share_a_circle_but_distant_changes_do_not(self):
        word = [(800 + i * 14, 300, 808 + i * 14, 316) for i in range(5)]
        self.assertEqual(len(self.circles(self.run_on(page(), page(*word, (800, 600, 840, 620))))), 2)

    def test_both_shots_get_the_same_crop_and_circle(self):
        tall = (1000, 2400)
        footer = (40, 2300, 700, 2320)
        self.circles(self.run_on(page(footer, size=tall), page(footer, (800, 300, 860, 320), size=tall)))
        before, after = self.out("before"), self.out("after")
        self.assertEqual(before.size, after.size)
        self.assertEqual(before.size, (1000, 600))
        for image in (before, after):
            reds = sum(n for n, (r, g, b) in image.getcolors(1 << 24) if r > 200 and g < 60 and b < 70)
            self.assertGreater(reds, 200)

    def test_one_window_is_not_cropped(self):
        self.circles(self.run_on(page(), page((800, 300, 860, 320))))
        self.assertEqual(self.out("after").size, (1000, 700))

    def test_a_large_empty_side_is_cut_off(self):
        wide = (2000, 700)
        self.circles(self.run_on(page(size=wide), page((800, 300, 860, 320), size=wide)))
        for name in ("before", "after"):
            self.assertEqual(self.out(name).size, (921, 700))

    def test_circle_does_not_cover_the_change(self):
        self.circles(self.run_on(page(), page((800, 300, 860, 320)), "--full"))
        self.assertEqual(self.out("after").crop((800, 300, 861, 321)).getcolors(), [(61 * 21, (20, 90, 200))])

    def test_identical_shots_are_an_error(self):
        self.assertEqual(self.run_on(page(), page()).returncode, 3)

    def test_a_pushed_down_page_asks_for_a_manual_circle(self):
        result = self.run_on(page(), page(shift=30))
        self.assertEqual(result.returncode, 4)
        self.assertFalse((self.dir / "out").exists())

    def test_content_that_only_moved_is_not_circled(self):
        def shop(*lines):
            image = Image.new("RGB", (1000, 700), "white")
            draw = ImageDraw.Draw(image)
            for i, (width, colour) in enumerate(lines):
                for x in range(40, 40 + width, 12):     # letters
                    draw.rectangle((x, 40 + i * 60, x + 7, 60 + i * 60 - x % 5), fill=colour)
            return image
        title, total, button = (300, "black"), (200, "navy"), (150, "gray")
        result = self.run_on(shop(title, button), shop(title, total, button))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([line.split()[-1] for line in result.stdout.splitlines() if "circled" in line], ["after"])
        (box,) = [tuple(map(int, line.split()[1:5])) for line in result.stdout.splitlines() if "circled" in line]
        for got, want in zip(box, (40, 100, 240, 121)):
            self.assertAlmostEqual(got, want, delta=6)

    def test_the_ring_takes_in_the_whole_phrase(self):
        words = [(800 + i * 14, 300, 808 + i * 14, 316) for i in range(5)]
        (box,) = self.circles(self.run_on(page(*words[:4]), page(*words)))
        self.assertAlmostEqual(box[0], 800, delta=4)

    def test_rings_that_would_touch_become_one(self):
        self.assertEqual(len(self.circles(self.run_on(page(), page((800, 300, 860, 320), (800, 345, 860, 365))))), 1)

    def test_manual_circle_wins(self):
        self.assertEqual(self.circles(self.run_on(page(), page(shift=30), "--circle", 40, 40, 700, 60)),
                         [(40, 40, 700, 60)])

    def test_ignored_area_is_not_circled(self):
        after = page((800, 300, 860, 320), (900, 10, 960, 30))
        self.assertEqual(len(self.circles(self.run_on(page(), after, "--ignore", 890, 0, 1000, 40))), 1)

    def test_hidden_data_is_gone(self):
        secret = (800, 100, 860, 120)
        self.circles(self.run_on(page(secret), page(secret, (800, 300, 860, 320)), "--full", "--hide", *secret))
        for name in ("before", "after"):
            self.assertEqual(self.out(name).crop(secret).getcolors(), [(60 * 20, (190, 194, 200))])

    def test_different_heights_are_padded_and_widths_rejected(self):
        taller = page((800, 300, 860, 320), size=(1000, 760))
        self.circles(self.run_on(page(), taller))
        self.assertEqual(self.out("before").size, self.out("after").size)
        self.assertEqual(self.run_on(page(), page(size=(900, 700))).returncode, 2)

    def test_never_overwrites_the_originals(self):
        page().save(self.dir / "before.png")
        page((800, 300, 860, 320)).save(self.dir / "after.png")
        kept = (self.dir / "before.png").read_bytes()
        result = Result(self.dir / "before.png", self.dir / "after.png", "--out", self.dir)
        self.assertEqual(result.returncode, 2)
        self.assertEqual((self.dir / "before.png").read_bytes(), kept)


if __name__ == "__main__":
    unittest.main()
