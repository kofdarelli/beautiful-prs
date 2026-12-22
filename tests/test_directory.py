"""The edition for the plugin directory must match the skill and hold no scripts."""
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


if __name__ == "__main__":
    unittest.main()
