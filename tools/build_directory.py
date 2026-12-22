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

# Scripts, installs, and names of image or font files: each gets a version refused.
FORBIDDEN = re.compile(r"\.py\b|\.mjs\b|archify|--no-circle|\bnpx\b|pip install|"
                       r"\.(?:png|jpe?g|gif|webp|svg|ico|bmp|avif|ttf|otf|woff2?|mp4)\b", re.I)

CIRCLE = """2. **Ring the change as you take the picture.** Just before each shot, lay an empty box over the
   page around what changed, 8 px bigger on every side. It floats on top, so nothing moves:

   ```css
   position: absolute; border: 4px solid #e5242a; border-radius: 14px; pointer-events: none;
   ```

   - Measure the text itself (a DOM `Range` gives its rectangle), not its paragraph, which is
     often as wide as the page. For a button, field or picture, measure the whole element.
   - Ring the whole phrase, such as "Total $51.00". If the new words joined a line that was already
     there, ring that whole line. If two rings would touch, draw one around both.
   - If something exists only in After, ring it there and leave Before without a ring.
   - If anyone would spot the change, skip the ring.
   - Crop both shots the same way, without large empty areas.

3. **Look at the images.** The ring must sit on the change, nothing else may differ unless you say so,
   a stranger must be able to tell which page this is, and nothing private may show. If the two
   look the same, the change isn't running: fix that first. Side by side, GitHub shows each about
   400 px wide: if the text is too small at that size, use a narrower window or a tighter crop.

"""

READ_CHANGE = """## 1. Get the change

Read the migration that will run, and the models, on both branches. Write the table and the diagram
from that. Show only the tables the change touches: primary key, changed columns, and links that are
new, removed or on a changed column. If only code around the models changed and no table or column
did, say so in one line and stop here.

## 2. Draw it

GitHub draws a Mermaid diagram from text in the body, so there is nothing to upload. Write the change
in the column's comment.

"""


def swap(text, start, end, new):
    """Replace everything from start up to end, and insist that both are there exactly once."""
    for mark in (start, end):
        if text.count(mark) != 1:
            sys.exit(f"build_directory.py: expected exactly one {mark!r}. Update the script.")
    return text[:text.index(start)] + new + text[text.index(end):]


def name_the_file(match):
    """The directory refuses an icon next to text that names an image file, so describe it instead."""
    return f"<{match[1]} {'video' if match[0].endswith('mp4') else 'picture'}>"


def build():
    skill = (ROOT / SKILL).read_text(encoding="utf-8")
    skill = swap(skill, "2. **Circle the change:**", "**Phone width too:**", CIRCLE)
    skill = swap(skill, "**Several pages:** repeat this", "### Video",
                 "**Several pages:** save each pair in its own folder, such as `$PR/cart` and `$PR/checkout`.\n\n")
    skill = swap(skill, "one command circles them all;\n  look at", " all the images together, once.",
                 "ring the changes in the same run;\n  look at")
    skill = swap(skill, "One retake each, then use", "\n- **Don't fight the setup.**",
                 "One retake each, then leave the ring out and name the change in the caption.")
    skill = swap(skill, "Use plain `![alt](./file.png)`:", "\n  The alt text says",
                 "Use plain `![alt](./<file>)`: `gh` does not upload\n  `<img src>`. Save the pictures as PNG "
                 "files, and put their real names wherever this page says\n  `<before picture>` or `<after picture>`.")
    skill = re.sub(r"\b(before|after)\.(?:png|mp4)\b", name_the_file, skill)
    schema = (ROOT / SCHEMA).read_text(encoding="utf-8")
    schema = swap(schema, "## 1. Get the change", "````markdown\n```mermaid", READ_CHANGE)
    schema = swap(schema, "**Either way,** put", " the table of changes right", "Put")
    for name, text in ((SKILL, skill), (SCHEMA, schema)):
        left = FORBIDDEN.search(text)
        if left:
            sys.exit(f"build_directory.py: {name} still mentions {left.group()!r}. Update the script.")
    return {
        SKILL: skill.encode(), SCHEMA: schema.encode(),
        ".claude-plugin/plugin.json": (ROOT / ".claude-plugin/plugin.json").read_bytes().replace(b"\r\n", b"\n"),
        ".claude-plugin/icon.png": (ROOT / ".claude-plugin/icon.png").read_bytes(),
        "LICENSE": (ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n"),
    }


def main():
    stale = []
    for name, data in build().items():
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
