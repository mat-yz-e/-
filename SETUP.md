# One-time setup

These are repository settings that only the owner can change. Everything else runs by itself.

1. **Let the weekly job open pull requests.** Settings → Actions → General → Workflow permissions: choose **Read and write permissions** and tick **Allow GitHub Actions to create and approve pull requests**. Until then, the weekly job still does its work, puts the result on the branch `bot/weekly-enrich`, and links to it in the run summary.
2. **Publish the website.** Settings → Pages → Build and deployment → Source: **GitHub Actions** (not "Deploy from a branch"). The `pages` workflow then publishes the site on every push to `main`; to publish right away, open Actions → **pages** → **Run workflow**. The page appears at https://mat-yz-e.github.io/-/, and `llms.txt` and `links.json` are served from the same address.
3. **Describe the repo** (gear icon next to "About" on the repo's front page):
   - Description: *Curated, dated index of ~1,200 AI research links (papers, repos, courses, tools), strongest in AI for science. Agent-ready: links.json, llms.txt, AGENTS.md.*
   - Website: https://mat-yz-e.github.io/-/
   - Topics: `ai`, `machine-learning`, `ai-for-science`, `scientific-machine-learning`, `awesome-list`, `research`, `papers`, `llms-txt`, `ai-agents`
4. **Fill in the lab website.** Edit `lab.json`: the lab's name, descriptor and mission, the research themes (each lists library topics), people, publications and news. Entries marked `"sample": true` are placeholders. When it's ready, set `"draft"` to `false` to remove the preview banner. Pushing to `main` publishes it.
5. **Check the two flagged titles** listed by `python scripts/validate.py` (a LinkedIn post and a dunya.com gallery).
6. Optional: add a `LICENSE` (for example CC0 or CC-BY-4.0) so others and their agents may reuse the index.
7. Optional, most valuable: write a one-line `why` for your must-read links. The search page shows it, and agents rank those links first.

## Adding links

- **From any browser or your phone:** New issue → **Add a link** (https://github.com/mat-yz-e/-/issues/new?template=add-link.yml). Paste URLs, pick a topic, submit; a bot adds them, publishes the site and closes the issue. It acts on issues opened by the repo's owners, organization members and collaborators; to retry one, use Actions → add-link → Run workflow with the issue number.
- **From a clone:** `python scripts/add.py <url> --topic "<Topic>" [--why "your note"]`, then commit and push.

## Using it

- **In the browser:** the lab website at https://mat-yz-e.github.io/-/, and the library at https://mat-yz-e.github.io/-/library/ (after step 2).
- **With coding agents in a clone** (Claude Code, Codex, Cursor and similar): they read `AGENTS.md` (Claude Code through `CLAUDE.md`) and the `ai-links` skill in `.claude/skills/`.
- **With any agent that can fetch a URL:** give it `https://raw.githubusercontent.com/mat-yz-e/-/main/llms.txt`.
- **From the command line:** `python scripts/query.py "molecular dynamics" protein --any --pack`.
