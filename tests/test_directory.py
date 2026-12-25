"""The edition for the plugin directory must match the skill and hold no scripts."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))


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

    def test_only_the_github_edition_adds_the_link(self):
        from build_openai import package
        skill = "skills/beautiful-prs/SKILL.md"
        self.assertIn("Built with the [Beautiful PRs]", (ROOT / skill).read_text(encoding="utf-8"))
        for text in ((ROOT / "directory" / skill).read_text(encoding="utf-8"), package()[skill].decode()):
            self.assertNotIn("Built with", text)
            self.assertNotIn("last line", text)

    def test_the_check_catches_what_the_directory_refused(self):
        from build_directory import problems
        for bad in ("gh pr create", "git push -u origin HEAD", "run npm install", "`$PR/cart`", "a `.env` file",
                    "![x](./<before picture>)", "[a](<link>)", "./before.png", "use --attach", "&#39;"):
            self.assertTrue(problems("README.md", bad), bad)
        for fine in ("Push the branch with Git.", "[text](references/schema.md)", "![alt](./before-picture)"):
            self.assertEqual(problems("skills/x.md", fine), [], fine)


if __name__ == "__main__":
    unittest.main()
