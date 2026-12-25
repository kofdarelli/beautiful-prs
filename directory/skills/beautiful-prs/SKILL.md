---
name: beautiful-prs
description: Write pull requests a reviewer understands in ten seconds, with a picture of what changed. Use whenever you open a GitHub pull request, write or rewrite its title or description, or add before/after screenshots to it. Circles visual changes in red and uploads the images with the GitHub CLI; uses real output, a diff, numbers or a schema diagram when the change isn't visual.
---

# Beautiful PRs

A reviewer should know what changed, and believe it works, before opening the diff.
**Every PR shows a picture of what changed**, with short text around it. One is often enough; use
as many as the change needs. A picture can be a screenshot, a diagram, a small table or a few lines
of real output.

## Be quick

This is the last small step of the work, not a project of its own. Aim for two minutes, not counting
the time the app takes to start or a slow test suite.

- **Use what you already have.** Screenshots, output and test results from this session count if the
  code hasn't changed since. Shoot the Before while the old version is still running, if you can.
- **Work in batches.** One script shoots every page of both versions; ring the changes in the same run;
  look at all the images together, once. Start the two versions at the same time.
- **Good enough is done.** Retake a picture only if it misleads: wrong page, private data, a ring on
  the wrong thing. One retake each, then leave the ring out and name the change in the caption.
- **Don't fight the setup.** If the old version won't start after two tries, show After only and say
  so. If the tests take minutes, let CI run them and put that under Not checked.
- **Small change, small PR.** For a fix of a few lines: the opening, the picture and Checked. Every
  other part is there only when it tells the reviewer something new.

## 1. Read your own diff

Once, before anything else: with Git, list the changed and untracked files, then read everything your
branch changes compared with the main branch on GitHub (or your base branch; without a remote, the
local one). Skip lock files and generated code.

- **A password, key or other secret: stop.** Change nothing, push nothing, open nothing.
  Finish reading, then tell the user which file and line, without repeating the value, along with
  anything else you found. Deleting it in a new commit is not enough, because the old commit still
  holds it, so offer to rewrite the commits that aren't pushed yet. If it was ever pushed, it has to
  be replaced with a new one where it came from.
- **Leftovers:** debug prints, commented-out code, a skipped test, stray files, and changes
  nobody asked for. Take out what you added and commit that. Ask about anything you didn't write.
- **A test for a bug fix has to catch the bug.** Run the new test on the old code: make the base
  worktree now (part 3) and copy the test in. It must fail there because of the bug, not a missing
  import. If it passes on both, it tests nothing: fix it. Skip this for a new feature.
- **It deletes data, changes what people pay, or changes who can log in or see what:** tell the user
  in plain words, and put that spot under "Look here first" even if the PR is small. No need to
  wait for an answer: an open PR changes nothing yet.

## 2. Pick the picture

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

**How many?** One for each thing a reviewer has to see, the most important first:

- **Different changes on several pages, or in several states** (empty, error, mobile): a picture of
  each. Before and After count as one picture. Pages that share one of the changes and have nothing
  else to show get a line of text, next to the pictures.
- **The same change on many pages,** such as a new header: the page where it matters most, then one
  line naming the other pages. Add a page only if it looks different there.
- **More than three:** show the first three and fold the rest (see "Several pictures" in part 4).
- **Pictures of unrelated changes:** tell the user it may read better as separate PRs. The number of
  pictures alone is not a reason to split.

## 3. Get both sides

For every kind of picture:

- **Make a folder outside the repo** for the images and the text, and note its full path: this
  page calls it the PR folder. Never commit PR images.
- **Before is the base branch, really running.** If you already made the change, get the
  latest base branch from GitHub and check it out as a separate worktree inside the PR folder (use
  the local base branch if there is no remote), so nobody's uncommitted work gets stashed. The
  worktree has no dependencies, private settings or local data: set up what it needs, and remove the
  worktree afterwards.
- **After is the same thing done the same way:** same data, same command, same page.
- **Nothing private.** Use made-up data, and check output and screenshots for names, emails,
  secrets and home folder paths. Uploads can't be taken back, and on a public repo anyone can see them.
- **Nothing invented.** Never edit a picture or output to show something that didn't happen. If you
  shorten output, mark the cut with `…`.

### Screenshots

1. Use whatever the project or you already have: its own browser tests or a
   browser tool. A window 800x600 at 2x pixel density suits most pages. Keep the scroll position the
   same, run the two versions on different ports, and shoot once the data has loaded.
2. **Ring the change as you take the picture.** Just before each shot, lay an empty box over the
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

**Phone width too:** when a page's layout changed, have your screenshot script open both versions
390 px wide as well, and look for sideways scrolling, overlaps and cut-off text. All fine: one line
under Checked, no picture. If this change broke it, fix it, or show it and say so. Skip this for
apps nobody opens on a phone.

**A bug that was already there:** tell the user, and leave it alone. Mention it in the PR only if a
reviewer would see it in the pictures.

**Several pages:** save each pair in its own folder inside the PR folder, such as `cart` and `checkout`.

### Video

Record the same steps on both sides, MP4, a few seconds, under 10 MB. A video only plays when it is
alone on its line, so no table: write "Before", then `![before](./before-video)` on its own line with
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

## 4. Write it

**Title:** what is different for the person using it, as an instruction, under 65 characters.
"Charge the discounted total on invoices", not "Fix bug in the invoice code". Follow the repo's own
title style (`fix:`, ticket numbers) if it has one. If several things changed, name the main one.

**Body:** save it as a Markdown file in the PR folder. Replace everything in `<…>` with what is true for this PR.
If the picture isn't a pair of screenshots, it takes the table's place.

```markdown
<The problem, as someone met it.> <Fixes #N>

<!-- beautiful-prs:picture -->

| Before | After |
|---|---|
| ![Before: <what it shows>](./before-picture) | ![After: <what it shows>](./after-picture) |
| <What was wrong.> | <What is right now.> |

<!-- /beautiful-prs:picture -->

**Look here first:** [file and line](link-to-the-line) <the choice made there, and why>

## What changes
- <What someone will see or get differently.>
- <What stays the same, if they would wonder.>

## Try it yourself
1. <How to open it.>
2. <What to do.> <What you should see, with the exact text or number.>

## Checked
- <What you did>: <what happened>
- `<test command>`: <how many passed>. `<the new test>` fails on main and passes here.
- **Not checked:** <the most likely thing to be wrong>

## Before you merge
- <What has to happen around the merge.>
- **Could break:** <who or what notices if this is wrong>
- **To undo:** <revert this PR, or what a revert won't bring back>
```

**Several pictures:** put them all between the two hidden comments, each under a bold line that names
the page and what to look at, so the row of captions is optional. Fold any after the third, keeping
the blank lines:

```markdown
**Cart:** <what changed here>

| Before | After |
|---|---|
| ![Before: <…>](./cart/before-picture) | ![After: <…>](./cart/after-picture) |

**Checkout:** <what changed here>

| Before | After |
|---|---|
| ![Before: <…>](./checkout/before-picture) | ![After: <…>](./checkout/after-picture) |

<details>
<summary><How many> more: <the page names></summary>

<the same bold line and table for each>

</details>
```

- **Opening:** one or two sentences, no heading. The problem as someone met it, then the
  issue link if there is one. With no report to go on, say what was wrong before the
  change. If you are guessing the reason, ask the user or leave it out.
- **Picture:** straight after. Use plain Markdown images: the GitHub CLI does not upload HTML ones.
  Save the pictures as PNG files, and put each one's real file name, with its ending, where this
  page says `before-picture` or `after-picture`.
  The alt text says what the image shows. The row under the images is one short sentence each,
  about the same length: the longer one makes its picture bigger.
  Keep the two hidden comments: they mark the part that is safe to replace later.
- **Look here first:** one or two places where a person's judgement matters: a choice that could
  have gone the other way, or the part you are least sure of. Say what you chose and why, not
  what the code does. Name the file and line, and
  link to that line on GitHub in the commit you push, not in the branch, so the link stays right.
  Leave it out if nothing
  was a real choice.
- **What changes:** behaviour, not files. Five bullets at most. Say what stays the same if a
  reviewer would wonder.
- **Try it yourself:** two to four steps for someone who can't read the code, each with the exact
  result to expect. Use only steps you ran and results you saw. Start from how to open it: a
  preview link if the repo makes one, else the command. Leave it out if there is nothing to try
  by hand, or if it would only repeat the picture.
- **Checked:** run the tests that cover the change, then list only what you ran or saw.
  If there are no tests, say so. Write "fails on main, passes here" only if you saw both.
- **Not checked** is required: name the most likely thing to be wrong that you did not test, or
  write "nothing I know of".
- **Before you merge:** migrations, new settings, deploy order, anyone who depends on the old
  behaviour. Say what could break, and whether reverting is enough: deleted data, sent emails,
  payments taken and a changed public API don't come back with a revert. Give facts, not a verdict
  like "low risk". Leave the section out when reverting undoes everything and nobody has to do
  anything.

Leave out file-by-file summaries, empty headings, emoji headings, praise for your own change
("robust", "comprehensive"), and "This PR…". If the text
around the picture is longer than one screen, cut what the diff already says.

**The repo's rules win.** If it has a pull request template, fill that in and put the picture at
the top of the matching section. Don't write that an AI made the PR, but if the project asks
people to disclose AI help, do.

## 5. Open it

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
