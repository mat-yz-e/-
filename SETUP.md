# One-time setup

1. In the repo's Settings → Actions → General → Workflow permissions, choose **Read and write permissions** and tick **Allow GitHub Actions to create and approve pull requests**. The weekly job needs both.
2. Actions tab → **links** → **Run workflow** once. It fills summaries, stars and dead-link status from arXiv and GitHub and opens a pull request; merge it. After that it runs every Monday.
3. Go through `MIGRATION_NOTES.md`: 23 titles derived from URLs, 3 dead links, and the Games entry "Cursor for Minecraft", which pointed to the TabTune URL.
4. Replace the wiki's Home page with a link to the repo, or switch the wiki off in Settings, so there is one place to edit. From now on, add links to `links.json`.
5. Optional: add a `LICENSE` (for example CC0 or CC-BY-4.0) so others and their agents may reuse the index.
6. Optional, most valuable: write a one-line `why` for your must-read links. Agents rank those first.

## Using it with agents

- **Claude Code, Codex, Cursor and similar, in a clone of the repo:** they read `AGENTS.md` (Claude Code through `CLAUDE.md`) and the `ai-links` skill in `.claude/skills/`.
- **Any agent that can fetch a URL:** give it `https://raw.githubusercontent.com/mat-yz-e/-/main/llms.txt`.
- **From the command line:** `python scripts/query.py "flow matching" protein --any --pack`.
