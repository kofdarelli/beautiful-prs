# Beautiful PRs

Ask Claude to open a pull request, and get one people can review in ten seconds: a picture of what
changed, ringed in red, with short honest text around it.

## What it does

- **Shows the change.** Before and After screenshots for pages, a diagram for database changes, a
  diff for an API or a rule, real output for command-line tools.
- **Reads the change first.** It takes out debug leftovers, and it stops and tells you if there is a
  password or key in there.
- **Proves the test works.** A test for a bug fix has to fail on the old code and pass on the new.
- **Tells the reviewer where to look first,** what was not checked, and how to undo it.
- **Stays small for small changes.** A part only appears when it says something new.

## Try it

- "Open a PR for this branch."
- "Rewrite the description of PR 42 and add before and after screenshots."
- "Show me the PR title and text for this change, but don't open it yet."

## What you need

- [GitHub CLI](https://cli.github.com) 2.99 or newer, signed in, with write access to the repo. It
  uploads the pictures.
- A way for Claude to take screenshots, such as a browser tool or your project's own browser tests.

## What it runs and sends

This plugin is instructions only: no scripts, hooks or servers. Following them, Claude runs `git`,
your project's own app and tests, and your own signed-in GitHub CLI. The only thing that leaves your
machine is the branch, text and pictures of the PR you asked for, and they go to GitHub. The plugin
stores nothing, and nothing is ever sent to the author.

## If something goes wrong

- **The pictures don't upload:** check the GitHub CLI version and that you can push to the repo.
  Otherwise Claude gives you the pictures to drag in.
- **The ring is on the wrong thing:** tell Claude which part of the page changed.
- **Anything else:** [open an issue](https://github.com/kofdarelli/beautiful-prs/issues).
- **A security problem:**
  [report it privately](https://github.com/kofdarelli/beautiful-prs/security/advisories/new).

The source, a real example PR, and an edition with scripts that find and circle the changes
automatically are [on GitHub](https://github.com/kofdarelli/beautiful-prs).

MIT licensed. Not affiliated with Anthropic.
