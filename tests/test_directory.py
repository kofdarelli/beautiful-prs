"""The edition for the plugin directory must match the skill and hold no scripts."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent


class DirectoryTest(unittest.TestCase):
    def test_it_is_up_to_date(self):
        result = subprocess.run([sys.executable, ROOT / "tools/build_directory.py", "--check"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_it_holds_only_text_and_the_icon(self):
        files = {p.relative_to(ROOT / "directory").as_posix() for p in (ROOT / "directory").rglob("*") if p.is_file()}
        self.assertEqual(files, {
            ".claude-plugin/plugin.json", ".claude-plugin/icon.png", "LICENSE", "README.md",
            "skills/beautiful-prs/SKILL.md", "skills/beautiful-prs/references/schema.md"})

    def test_no_text_names_an_image_or_the_icon(self):
        for path in (ROOT / "directory").rglob("*"):
            if path.suffix in (".md", ".json") or path.name == "LICENSE":
                found = re.search(r"\.(png|jpe?g|gif|webp|svg|ico|bmp|avif|ttf|otf|woff2?)\b|\bicon\b",
                                  path.read_text(encoding="utf-8"), re.I)
                self.assertIsNone(found, f"{path.name}: {found}")


if __name__ == "__main__":
    unittest.main()
