# Privacy

Beautiful PRs is a set of instructions, with two small scripts in some editions, that your coding agent
follows on your own computer. It has no server, no account and no tracking.

**What the author collects:** nothing. No usage numbers, no code, no pictures, no personal data.

**What it uses on your computer, and why:** your repository's changes, your app's screens and your
test results, to write the pull request you asked for. The scripts compare screenshots and
database models. They make no network calls.

**Who receives something:**

- **GitHub,** when you ask for a pull request: your branch, the text and the pictures, sent by your own
  signed-in GitHub CLI. On a public repository, anyone can see them.
- **The company behind your agent,** such as OpenAI or Anthropic: whatever the agent reads while it
  works, as in any other session. Their own privacy policy covers that.

**How long it is kept:** Beautiful PRs keeps nothing itself. Working pictures and text stay in a folder on your
computer until you delete it. GitHub keeps what you upload under its
[own privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).

**What you control:** you can ask to see the title, text and pictures before anything is sent. You can
edit a pull request at any time, but an uploaded picture may stay reachable by its link. The skill
tells the agent to use made-up data and to stop if it finds a password or key. Agents make
mistakes, so look at the pictures yourself when it matters.

**Questions:** [open an issue](https://github.com/kofdarelli/beautiful-prs/issues), or
[write privately](https://github.com/kofdarelli/beautiful-prs/security/advisories/new) about a
security problem.

Last changed: December 22, 2026.
