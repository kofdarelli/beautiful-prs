<div align="center">

<img src="assets/icon.webp" width="220" alt="Two clay characters at a desk: one types on a laptop, the other circles something on paper with a red marker">

# Beautiful PRs

**Ask your agent to open a PR. Get one people can review in ten seconds.**

[Install](#install) · [See a real one](https://github.com/kofdarelli/beautiful-prs/pull/1) · [How it works](#a-picture-first-then-short-text)

<img src="assets/example.png" width="720" alt="A pull request with Before and After screenshots of an invoice. The total and the Pay button are circled in red in both.">

</div>

## Install

**Claude Code**

```
/plugin install beautiful-prs --marketplace kofdarelli/beautiful-prs
```

**Codex, Cursor and other agents**

```bash
npx skills add kofdarelli/beautiful-prs
```

Then ask your agent to open a PR, as you already do.

## A picture first, then short text

An agent can write 400 words about a change and still leave you hunting for it. This skill has one
main rule: **every PR shows a picture of what changed.** The agent picks the kind that fits.

| You changed | The reviewer sees |
|---|---|
| A page or button | Before and After, circled in red |
| The database | A diagram of the tables you touched |
| An API | A diff of the response |
| Logic nobody can see | The rule before and after, in plain words |
| An animation or a flow | A short video of each |
| Speed or size | The numbers, and how they were measured |
| Command output | The output, before and after |

One is often enough. If several pages change, each gets its own Before and After, the most important
first, and anything past the third is folded away.

Around it: why, what changes, and what was checked. The agent also has to say what it did
**not** check, which is usually the first thing a reviewer needs to know.

## The red circles

The agent doesn't guess where to draw them. `circle.py` compares the two screenshots, rings
whatever differs, skips what only moved down the page, and crops long pages the same way:

```bash
python circle.py raw-before.png raw-after.png --out pr/
```

| Before | After |
|---|---|
| ![Before: total $984.00, circled](assets/before.png) | ![After: total $885.60, circled](assets/after.png) |

It stops if the two shots are identical, which catches the PR whose After was taken without the
change running. If half the page moved, it says so instead of circling everything. It can cover
private data, and skip things like clocks. Its only dependency is Pillow, and nothing leaves your
machine.

## Database changes

A changed model or migration gets a picture too. Green is new, orange changed, struck through is gone.

![A discount table is added and linked to invoice, two columns change, and the legacy_coupon table is removed](assets/schema.png)

This is drawn by [Archify](https://github.com/tt-a1i/archify) if you have it installed. Without it you
get the same change as a plain Mermaid diagram, which GitHub draws itself. For SQLAlchemy the
diagram is generated from your models; for other tools the agent draws it from the migration.

## What a PR looks like

```markdown
Customers with a discount code saw the full price on their invoice. Fixes #214.

| Before | After |
|---|---|
| (screenshot) | (screenshot) |
| The total ignores the discount. | The total and the button both include it. |

## What changes
- Invoices, and the Pay button, show the price after the discount.
- Invoices without a code look exactly as before.

## Checked
- Paid a $984.00 invoice with SPRING10: charged $885.60.
- `npm test`: 48 passed, including a new one for this case.
- **Not checked:** the PDF export, which has its own total.

## Before you merge
- **Could break:** nothing outside invoices. The checkout page has its own total.
- **To undo:** revert. Invoices already emailed keep whichever total they were sent with.
```

Your repo's own pull request template wins if you have one. The full format is in
[SKILL.md](skills/beautiful-prs/SKILL.md): plain text, easy to fork for your team.

## What you need

- **[GitHub CLI](https://cli.github.com) 2.99 or newer**, to upload the images. They go to GitHub's
  own storage, never into your repo. It needs write access, so for a fork of someone else's
  project you drag the images in yourself.
- **Python 3.9+** with the Pillow package, for the circles.
- **A way for your agent to take screenshots**, such as Playwright or a built-in browser.
- **Archify** for the coloured database diagrams. Optional. Generating them from SQLAlchemy needs
  Python 3.12+.

## What it runs and sends

- Two Python scripts from this repo, on your machine. They make no network calls.
- `git` and your own signed-in `gh`, to push your branch and open the PR you asked for. That is the
  only time anything leaves your machine: the PR's text and pictures go to GitHub.
- Archify, only if you installed it yourself.

It has no hooks, no server and no tracking, and it stores nothing.

## Contributing

Pull requests are welcome. You can guess what they should look like.

## Credits

The merge notes and logic diffs were inspired by Matt Pocock's
[`/pr`](https://github.com/mattpocock/skills), whose visuals come from Dex Horthy's
[`show-me`](https://github.com/humanlayer/skills). Replacing only the picture on updates is an idea
from Vercel Labs' [before-and-after](https://github.com/vercel-labs/before-and-after). Database
diagrams are drawn by [Archify](https://github.com/tt-a1i/archify).

The picture of the two characters is AI-generated. This project isn't affiliated with Anthropic or
OpenAI.

MIT licensed.
