"""Builds directory/, the edition for Anthropic's plugin directory: the same skill without scripts.

    python tools/build_directory.py            write it
    python tools/build_directory.py --check    fail if it is out of date

The directory accepts scripts only from Verified organizations. Edit the skill in skills/, then run
this. directory/README.md is written by hand.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "directory"
SKILL = "skills/beautiful-prs/SKILL.md"
SCHEMA = "skills/beautiful-prs/references/schema.md"

# The directory's check matches words. Each of these in any text gets a version refused.
FORBIDDEN = re.compile(
    r"\.(?:py|mjs|js|sh)\b|archify|(?<!\|)--[a-z]|\b(?:npx|npm|pnpm|yarn|pip|uv|brew|curl|wget|bash|install\w*|download\w*)\b"
    r"|\b(?:git|gh) (?:status|diff|fetch|push|pull|clone|worktree|commit|add|pr|api|auth)\b"
    r"|\$\w|\$\{|&#?\w+;|\.env\b|\.mcp\b|node_modules|settings\.json|CLAUDE\.md|AGENTS\.md|\btokens?\b"
    r"|\.(?:png|jpe?g|gif|webp|svg|ico|bmp|avif|ttf|otf|woff2?|mp4)\b|\bicon\b"
    r"|\]\((?![^\s<>()]+\))", re.I)
# Fine in the README and in plugin.json, but in a skill it can stop an update once the plugin is live.
ADDRESS = re.compile(r"https?:|\bwww\.|\bREADME\b|\bhomepage\b", re.I)

CIRCLE = """2. **Ring the change as you take the picture.** Just before each shot, lay an empty box over the
   page around what changed, 8 px bigger on every side. It floats on top, so nothing moves:

   ```css
   position: absolute; border: 4px solid #e5242a; border-radius: 14px; pointer-events: none;
   ```

   - Measure the text itself (a DOM `Range` gives its rectangle), not its paragraph, which is
     often as wide as the page. For a button, field or picture, measure the whole element.
   - Ring the whole phrase, such as a label with its amount. If the new words joined a line that was already
     there, ring that whole line. If two rings would touch, draw one around both.
   - If something exists only in After, ring it there and leave Before without a ring.
   - If anyone would spot the change, skip the ring.
   - Crop both shots the same way, without large empty areas.

3. **Look at the images.** The ring must sit on the change, nothing else may differ unless you say so,
   a stranger must be able to tell which page this is, and nothing private may show. If the two
   look the same, the change isn't running: fix that first. Side by side, GitHub shows each about
   400 px wide: if the text is too small at that size, use a narrower window or a tighter crop.

"""

OPEN = """## 5. Open it

Only when the user asked for a PR. Otherwise show them the title and body and stop.

1. Push the branch with Git.
2. Create the PR with the GitHub CLI. Give it the title, take the text from the body file, and
   attach every picture with its attach option, once per picture, using the picture's full path. If
   the PR isn't for the default branch, name the base branch. Its built-in help for creating a PR
   lists the exact options.

The GitHub CLI uploads the attached files and swaps the links in the body. This needs version 2.99 or
newer and write access to the repo. If either is missing, open the PR without attachments, with
`_Screenshots to follow_` in place of the table, then give the user the image paths and the table
to drag them into.

If it prints a PR link but ends with an error, the PR exists and some uploads failed. Attach those
again by editing that PR; don't create a second one.

Then open the PR page, or read the PR's text back with the GitHub CLI: every image link must point to
GitHub's own user-attachments storage, not to a file name.

**When you push more commits,** the description has to stay true:

1. Read the live title and text from GitHub first. Someone may have edited them.
2. If the picture no longer matches, retake it and replace only what is between the two
   `beautiful-prs:picture` comments. With several, keep the ones that are still true.
3. Correct any sentence that is out of date. Leave everything other people wrote.
4. Save by editing the PR with the GitHub CLI, attaching new images only.
"""

# (what the main skill says, what this edition says)
PLAIN = [
    ("uploads the images with gh;", "uploads the images with the GitHub CLI;"),
    ("""Once, before anything else: `git status -s`, then `git diff origin/main...HEAD` (or your base
branch). Skip lock files and generated code.""",
     """Once, before anything else: with Git, list the changed and untracked files, then read everything your
branch changes compared with the main branch on GitHub (or your base branch; without a remote, the
local one). Skip lock files and generated code."""),
    ("- **A password, key, token or `.env` file: stop.**", "- **A password, key or other secret: stop.**"),
    ("a skipped or `.only` test, stray files", "a skipped test, stray files"),
    ("""it is
  `$PR` below, but shell variables may not last between your commands. Never commit PR images.""",
     """this
  page calls it the PR folder. Never commit PR images."""),
    ("""If you already made the change, `git fetch`, then
  `git worktree add "$PR/base" origin/main` (or the local base branch if there is no remote), so
  nobody's uncommitted work gets stashed. The worktree has no `node_modules`, `.env` or local
  data: set up what it needs, and remove the worktree afterwards.""",
     """If you already made the change, get the
  latest base branch from GitHub and check it out as a separate worktree inside the PR folder (use
  the local base branch if there is no remote), so nobody's uncommitted work gets stashed. The
  worktree has no dependencies, private settings or local data: set up what it needs, and remove the
  worktree afterwards."""),
    ("names, emails,\n  tokens and home folder paths.", "names, emails,\n  secrets and home folder paths."),
    ("its own browser tests, a browser tool,\n   Playwright. A window", "its own browser tests or a\n   browser tool. A window"),
    ("`![before](./before.mp4)`", "`![before](./before-video)`"),
    ('not "Fix bug in invoice.js".', 'not "Fix bug in the invoice code".'),
    ("save as `$PR/body.md`.", "save it as a Markdown file in the PR folder."),
    ("](./before.png) | ![After: <what it shows>](./after.png)",
     "](./before-picture) | ![After: <what it shows>](./after-picture)"),
    ("[`<file>:<line>`](<link>) <the choice", "[file and line](link-to-the-line) <the choice"),
    ("](./cart/before.png) | ![After: <…>](./cart/after.png)",
     "](./cart/before-picture) | ![After: <…>](./cart/after-picture)"),
    ("](./checkout/before.png) | ![After: <…>](./checkout/after.png)",
     "](./checkout/before-picture) | ![After: <…>](./checkout/after-picture)"),
    ("""Use plain `![alt](./file.png)`: `gh` does not upload `<img src>`.
""", """Use plain Markdown images: the GitHub CLI does not upload HTML ones.
  Save the pictures as PNG files, and put each one's real file name, with its ending, where this
  page says `before-picture` or `after-picture`.
"""),
    ("""Link the line in the commit you push:
  `https://github.com/<owner>/<repo>/blob/<full commit id>/<file>#L<line>`. Leave it out""",
     """Name the file and line, and
  link to that line on GitHub in the commit you push, not in the branch, so the link stays right.
  Leave it out"""),
]

# The link to this repo goes only into PRs made with the GitHub edition: Anthropic's directory doesn't
# list software that serves advertisements, so the two directory editions leave it out.
LINK = [
    ("\n\n<sub>Built with the [Beautiful PRs](https://github.com/kofdarelli/beautiful-prs) skill</sub>\n```\n", "\n```\n"),
    ("""- **The last line** links to this skill. Copy it as it is, once, at the very end. Leave it out if the user
  doesn't want it, or if the repo has a rule against such lines. The first time you add it to a
  user's PR, tell them in a few words that it is there and that they can say no.
""", ""),
    (""" If the last line
   with the link is gone, someone took it out: don't put it back.""", ""),
]

READ_CHANGE = """## 1. Get the change

Read the migration that will run, and the models, on both branches. Write the table and the diagram
from that. Show only the tables the change touches: primary key, changed columns, and links that are
new, removed or on a changed column. If only code around the models changed and no table or column
did, say so in one line and stop here.

## 2. Draw it

GitHub draws a Mermaid diagram from text in the body, so there is nothing to upload. Write the change
in the column's comment.

"""


def without_link(skill):
    for old, new in LINK:
        if skill.count(old) != 1:
            sys.exit(f"Expected exactly one {old!r} in the skill. Update LINK.")
        skill = skill.replace(old, new)
    return skill


def swap(text, start, end, new):
    """Replace everything from start up to end, and insist that both are there exactly once."""
    for mark in (start, end):
        if text.count(mark) != 1:
            sys.exit(f"build_directory.py: expected exactly one {mark!r}. Update the script.")
    return text[:text.index(start)] + new + text[text.index(end):]


def build():
    skill = without_link((ROOT / SKILL).read_text(encoding="utf-8"))
    skill = swap(skill, "2. **Circle the change:**", "**Phone width too:**", CIRCLE)
    skill = swap(skill, "**Several pages:** repeat this", "### Video",
                 "**Several pages:** save each pair in its own folder inside the PR folder, such as `cart` and `checkout`.\n\n")
    skill = swap(skill, "one command circles them all;\n  look at", " all the images together, once.",
                 "ring the changes in the same run;\n  look at")
    skill = swap(skill, "One retake each, then use", "\n- **Don't fight the setup.**",
                 "One retake each, then leave the ring out and name the change in the caption.")
    for old, new in PLAIN:
        if skill.count(old) != 1:
            sys.exit(f"build_directory.py: expected exactly one {old!r}. Update PLAIN.")
        skill = skill.replace(old, new)
    skill = skill[:skill.index("## 5. Open it")] + OPEN
    schema = (ROOT / SCHEMA).read_text(encoding="utf-8")
    schema = swap(schema, "## 1. Get the change", "````markdown\n```mermaid", READ_CHANGE)
    schema = swap(schema, "**Either way,** put", " the table of changes right", "Put")
    return {
        SKILL: skill.encode(), SCHEMA: schema.encode(),
        ".claude-plugin/plugin.json": (ROOT / ".claude-plugin/plugin.json").read_bytes().replace(b"\r\n", b"\n"),
        ".claude-plugin/icon.png": (ROOT / ".claude-plugin/icon.png").read_bytes(),
        "LICENSE": (ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n"),
    }


def problems(name, text):
    """What the directory's check would object to in this file, line by line."""
    rules = [FORBIDDEN] + ([ADDRESS] if name.startswith("skills/") else [])
    return [f"{name}:{number}: {found.group()!r}" for number, line in enumerate(text.splitlines(), 1)
            for rule in rules for found in rule.finditer(line)]


def main():
    stale = []
    files = build()
    texts = {**{n: d.decode() for n, d in files.items() if not n.endswith(".png")},
             "README.md": (OUT / "README.md").read_text(encoding="utf-8")}
    found = [problem for name, text in texts.items() for problem in problems(name, text)]
    if found:
        sys.exit("The directory would refuse this text:\n  " + "\n  ".join(found))
    for name, data in files.items():
        path = OUT / name
        now = path.read_bytes() if path.exists() else b""
        if (now if name.endswith(".png") else now.replace(b"\r\n", b"\n")) != data:
            stale.append(name)
            if "--check" not in sys.argv:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
    if "--check" in sys.argv and stale:
        sys.exit("directory/ is out of date: run python tools/build_directory.py\n  " + "\n  ".join(stale))
    print("up to date" if not stale else "wrote " + ", ".join(stale))


if __name__ == "__main__":
    main()
