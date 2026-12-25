"""Packs dist/beautiful-prs-openai.zip, the upload for OpenAI's plugin directory (ChatGPT and Codex).

    python tools/build_openai.py

It is the skill in skills/, scripts included, with the listing in openai/ and the few changes below.
The limits checked here are from https://developers.openai.com/plugins/deploy/submission-errors
"""
import json
import re
import sys
import zipfile
from pathlib import Path

from build_directory import without_link

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist/beautiful-prs-openai.zip"
SKILL = "skills/beautiful-prs/"

INTRO = "of real output.\n\n## Be quick\n"
USER_FIRST = """of real output.

**What the user asks for comes first.** If they want it done differently, such as no picture, other
headings or no PR yet, do it their way.

## Be quick
"""
CATEGORIES = {"Productivity", "Creativity", "Developer Tools", "Business & Operations", "Data & Analytics",
              "Communication", "Education & Research", "Security", "Finance", "Healthcare", "Travel",
              "Entertainment", "Other"}


def swap(text, old, new):
    if text.count(old) != 1:
        sys.exit(f"Expected exactly once in the skill, found {text.count(old)} times: {old[:60]!r}")
    return text.replace(old, new)


def without_archify(text):
    """Archify is someone else's skill. This package stands on its own, so diagrams are Mermaid."""
    text = swap(text, " --target models:db \\\n  --archify \"$PR/schema.json\"\n", " --target models:db\n")
    text = swap(text, "It prints a Mermaid diagram and a table of changes, and writes the same diagram for Archify. Use\n"
                      "one diagram, not both.\n", "It prints a Mermaid diagram and a table of changes.\n")
    start, end = text.index("**With [Archify]"), text.index("**With Mermaid, otherwise.** GitHub draws")
    text = text[:start] + "Use Mermaid. GitHub draws" + text[end + len("**With Mermaid, otherwise.** GitHub draws"):]
    text = swap(text, "**Either way,** put the table", "Put the table")
    return text


def package():
    """Every file in the ZIP, by its path there."""
    files = {p.relative_to(ROOT).as_posix(): p.read_bytes().replace(b"\r\n", b"\n")
             for p in sorted((ROOT / SKILL).rglob("*")) if p.is_file() and "__pycache__" not in p.parts}
    for name, change in ((SKILL + "SKILL.md", lambda t: without_link(swap(t, INTRO, USER_FIRST))),
                         (SKILL + "references/schema.md", without_archify)):
        files[name] = change(files[name].decode()).encode()
    for name, source in ((".codex-plugin/plugin.json", "openai/.codex-plugin/plugin.json"),
                         (SKILL + "agents/openai.yaml", "openai/agents/openai.yaml"),
                         ("LICENSE", "LICENSE")):
        files[name] = (ROOT / source).read_bytes().replace(b"\r\n", b"\n")
    files["assets/icon.png"] = (ROOT / ".claude-plugin/icon.png").read_bytes()
    return files


def problems(files):
    found = []

    def need(ok, message):
        if not ok:
            found.append(message)

    manifest = json.loads(files[".codex-plugin/plugin.json"])
    listing = manifest["interface"]
    version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    need(manifest["version"] == version, f"version is {manifest['version']}, the skill's is {version}")
    need(len(manifest["description"]) <= 1024, "description is over 1024 characters")
    need(len(manifest["keywords"]) <= 25, "more than 25 keywords")
    for field, limit in (("displayName", 30), ("shortDescription", 30), ("developerName", 80), ("longDescription", 4000)):
        need(0 < len(listing[field].strip()) <= limit, f"{field} must be 1 to {limit} characters")
        need(field == "longDescription" or "\n" not in listing[field], f"{field} must fit on one line")
    need(listing["category"] in CATEGORIES, "unknown category")
    need(len(listing["capabilities"]) <= 20 and all(0 < len(c) <= 120 for c in listing["capabilities"]), "capabilities")
    prompts = listing["defaultPrompt"]
    need(len(prompts) <= 3 and len(set(prompts)) == len(prompts), "at most 3 starter prompts, all different")
    need(all(0 < len(p) <= 128 and "@" not in p for p in prompts), "a starter prompt is over 128 characters or has an @")
    for field in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        need(listing[field].startswith("https://") and len(listing[field]) <= 1024, f"{field} must be an https address")
    for field in ("composerIcon", "logo"):
        need(listing[field].startswith("./") and listing[field][2:] in files, f"{field} is not in the package")
    icon = files["assets/icon.png"]
    width, height = int.from_bytes(icon[16:20], "big"), int.from_bytes(icon[20:24], "big")
    need(icon[:8] == b"\x89PNG\r\n\x1a\n" and width == height and 48 <= width <= 4096 and len(icon) <= 5 << 20, "icon")

    skill = files[SKILL + "SKILL.md"].decode()
    head = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", skill)
    need(head and len(head[2]) <= 1024 and len(f"{manifest['name']}:{head[1]}") <= 64, "SKILL.md name or description")
    for name, data in files.items():
        if name.endswith((".md", ".yaml")):
            need(not re.search(r"claude|anthropic|archify", data.decode(), re.I), f"{name} names another product")
            for link in re.findall(r"\]\((references/[^)]+|scripts/[^)]+)\)", data.decode()):
                need(SKILL + link in files, f"{name} links to {link}, which is missing")
    return found


def main():
    files = package()
    found = problems(files)
    if found:
        sys.exit("Not packed:\n" + "\n".join(found))
    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))  # same input, same ZIP
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, files[name])
    print(f"{OUT.relative_to(ROOT).as_posix()}: {len(files)} files, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
