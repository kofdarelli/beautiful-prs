---
name: beautiful-prs
description: Write pull requests a reviewer understands in ten seconds, with one picture of what changed. Use whenever you open a GitHub pull request, write or rewrite its title or description, or add before/after screenshots to it. Circles visual changes in red and uploads the images with gh; uses real output, a diff, numbers or a schema diagram when the change isn't visual.
---

# Beautiful PRs

A reviewer should know what changed, and believe it works, before opening the diff.
**Every PR gets one picture of what changed**, and short text around it. A picture can be a
screenshot, a diagram, a small table or a few lines of real output.

## 1. Pick the picture

Pick by what changed, not by what is easy to produce.

| What changed | The picture |
|---|---|
| Something visible | Before and After screenshots, the change circled |
| A whole new screen | One After screenshot, no circle |
| Motion, or several steps | A video of a few seconds, before and after |
| Command output, logs, an error message | Before and After output, in code blocks |
| An API | A `diff` block of the request or response |
| Speed, size or cost | A small table: before, after, how it was measured |
| Database tables or columns | A schema diagram: read [references/schema.md](references/schema.md) |
| How parts talk to each other | A Mermaid sequence diagram, 6 arrows at most |
| Logic nobody can see | The rule before and after, as a short pseudocode `diff` |
| Structure only | A short file tree as a `diff` block |
| Docs, config, dependency bumps | The one exception: none. |

Two kinds of change can need two pictures. More than three usually means it should be two PRs.

## 2. Get both sides

For every kind of picture:

- **Make a folder outside the repo** for the images and the text, and note its full path: it is
  `$PR` below, but shell variables may not last between your commands. Never commit PR images.
- **Before is the base branch, really running.** If you already made the change, `git fetch`, then
  `git worktree add "$PR/base" origin/main` (or the local base branch if there is no remote), so
  nobody's uncommitted work gets stashed. The worktree has no `node_modules`, `.env` or local
  data: set up what it needs, and remove the worktree afterwards.
- **After is the same thing done the same way:** same data, same command, same page.
- **Nothing private.** Use made-up data, and check output and screenshots for names, emails,
  tokens and home folder paths. Uploads can't be taken back, and on a public repo anyone can see them.
- **Nothing invented.** Never edit a picture or output to show something that didn't happen. If you
  shorten output, mark the cut with `…`.

### Screenshots

1. Use whatever the project or you already have: its own browser tests, a browser tool,
   Playwright. A window 800x600 at 2x pixel density suits most pages. Keep the scroll position the
   same, run the two versions on different ports, and shoot once the data has loaded.
2. **Circle the change:**

   ```bash
   python scripts/circle.py "$PR/raw-before.png" "$PR/raw-after.png" --out "$PR"
   ```

   The script is in this skill's folder, so use its full path. It needs the Pillow package: if
   that is missing, ask the user before installing it. It compares the two shots, rings what differs in both,
   crops tall or very wide ones the same way, and writes `$PR/before.png` and `$PR/after.png`.

   | It says | Do this |
   |---|---|
   | No difference found | The After shot is wrong, or the change isn't running. Fix that first. |
   | Too much changed | If anyone would spot it, add `--no-circle`. If one thing pushed the page down, circle the cause: `--circle X0 Y0 X1 Y1`. |
   | It circled a clock, avatar or ad | `--ignore X0 Y0 X1 Y1` |

3. **Look at both images.** The circle must sit on the change, a stranger must be able to tell
   which page this is, and nothing private may show (cover it with `--hide X0 Y0 X1 Y1`). Side by
   side, GitHub shows each about 400 px wide: if the text is too small at that size, use a
   narrower window or `--crop X0 Y0 X1 Y1`.

### Video

Record the same steps on both sides, MP4, a few seconds, under 10 MB. A video only plays when it is
alone on its line, so no table: write "Before", then `![before](./before.mp4)` on its own line with
blank lines around it, then the same for After. Attach it like an image.

### Logic

Show the decision, not the code: 12 lines at most, in words a non-author follows.

````markdown
```diff
 when a payment fails
-  cancel the order
+  wait 10 minutes and try again, 3 times at most
+  then cancel the order and email the customer
```
````

### Command output

Show the command, then a Before block and an After block, a few lines each. Trim long lines.

````markdown
`<the command>`

Before:
```
<real output>
```
After:
```
<real output>
```
````

## 3. Write it

**Title:** what is different for the person using it, as an instruction, under 65 characters.
"Charge the discounted total on invoices", not "Fix bug in invoice.js". Follow the repo's own
title style (`fix:`, ticket numbers) if it has one. If several things changed, name the main one.

**Body:** save as `$PR/body.md`. Replace everything in `<…>` with what is true for this PR.
If the picture isn't a pair of screenshots, it takes the table's place.

```markdown
<The problem, as someone met it.> <Fixes #N>

<!-- beautiful-prs:picture -->

| Before | After |
|---|---|
| ![Before: <what it shows>](./before.png) | ![After: <what it shows>](./after.png) |
| <What was wrong.> | <What is right now.> |

<!-- /beautiful-prs:picture -->

## What changes
- <What someone will see or get differently.>
- <What stays the same, if they would wonder.>

## Checked
- <What you did>: <what happened>
- `<test command>`: <how many passed>. <What the new test covers.>
- **Not checked:** <the most likely thing to be wrong>

## Before you merge
- <What has to happen around the merge.>
- **Could break:** <who or what notices if this is wrong>
- **To undo:** <revert this PR, or what a revert won't bring back>
```

- **Opening:** one or two sentences, no heading. The problem as someone met it, then the
  issue link if there is one. With no report to go on, say what was wrong before the
  change. If you are guessing the reason, ask the user or leave it out.
- **Picture:** straight after. Use plain `![alt](./file.png)`: `gh` does not upload `<img src>`.
  The alt text says what the image shows. The row under the images is one short sentence each,
  about the same length: the longer one makes its picture bigger.
  Keep the two hidden comments: they mark the part that is safe to replace later.
- **What changes:** behaviour, not files. Five bullets at most. Say what stays the same if a
  reviewer would wonder.
- **Checked:** run the tests that cover the change, then list only what you ran or saw.
  If there are no tests, say so.
  **Not checked** is required: name the most likely thing to be wrong that you did not test, or
  write "nothing I know of".
- **Before you merge:** migrations, new settings, deploy order, anyone who depends on the old
  behaviour. Say what could break, and whether reverting is enough: deleted data, sent emails and
  a changed public API don't come back with a revert. Give facts, not a verdict like "low risk".
  Leave the section out when reverting undoes everything and nobody has to do anything.

Leave out file-by-file summaries, empty headings, emoji headings, praise for your own change
("robust", "comprehensive"), and "This PR…". If the text
around the picture is longer than one screen, cut what the diff already says.

**The repo's rules win.** If it has a pull request template, fill that in and put the picture at
the top of the matching section. Don't add a "generated by" line, but if the project asks people
to disclose AI help, do.

## 4. Open it

Only when the user asked for a PR. Otherwise show them the title and body and stop.

```bash
git push -u origin HEAD
gh pr create --title "…" --body-file "$PR/body.md" \
  --attach "$PR/before.png" --attach "$PR/after.png"
```

`gh` uploads the files and swaps the links in the body. This needs `gh` 2.99 or newer and write
access to the repo. If either is missing, open the PR without `--attach`, with `_Screenshots to
follow_` in place of the table, then give the user the image paths and the table to drag them into.

If `gh` prints a PR link but exits with an error, the PR exists and some uploads failed. Attach
those again with `gh pr edit`; don't create a second PR.

Then open the PR page or run `gh pr view --json body`: every image link must start with
`https://github.com/user-attachments/`.

**When you push more commits,** the description has to stay true:

1. Fetch the live text: `gh pr view --json title,body`. Someone may have edited it.
2. If the picture no longer matches, retake it and replace only what is between the two
   `beautiful-prs:picture` comments.
3. Correct any sentence that is out of date. Leave everything other people wrote.
4. Save with `gh pr edit --body-file "$PR/body.md"`, with `--attach` for new images only.
