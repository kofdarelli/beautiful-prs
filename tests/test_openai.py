"""The ZIP for OpenAI's directory must follow its limits and still be the same skill."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build_openai import SKILL, package, problems


class OpenAITest(unittest.TestCase):
    def test_it_meets_the_limits(self):
        self.assertEqual(problems(package()), [])

    def test_the_scripts_are_the_same(self):
        files = package()
        for name in ("scripts/circle.py", "scripts/schema_diff.py"):
            self.assertEqual(files[SKILL + name], (ROOT / SKILL / name).read_bytes().replace(b"\r\n", b"\n"))

    def test_only_these_files_go_in(self):
        self.assertEqual(set(package()), {
            ".codex-plugin/plugin.json", "LICENSE", "assets/icon.png", SKILL + "SKILL.md", SKILL + "agents/openai.yaml",
            SKILL + "references/schema.md", SKILL + "scripts/circle.py", SKILL + "scripts/schema_diff.py"})

    def test_mistakes_are_caught(self):
        for name, old, new in (
                (".codex-plugin/plugin.json", b"PRs that show what changed", b"PRs that show everything that changed"),
                (".codex-plugin/plugin.json", b"Developer Tools", b"Tools"),
                (".codex-plugin/plugin.json", b"./assets/icon.png", b"./assets/logo.png"),
                (SKILL + "SKILL.md", b"# Beautiful PRs", b"# Beautiful PRs for Claude"),
                (SKILL + "SKILL.md", b"references/schema.md", b"references/gone.md")):
            files = package()
            self.assertIn(old, files[name])
            files[name] = files[name].replace(old, new)
            self.assertTrue(problems(files), new)


if __name__ == "__main__":
    unittest.main()
