# indpriyanshuraj.github.io

My contribution log: every commit, pull request, review, issue and addon release across
[`indpriyanshuraj`](https://github.com/indpriyanshuraj) and
[`indpriyanshuraj-bot`](https://github.com/indpriyanshuraj-bot), searchable and filterable.

Live at <https://indpriyanshuraj.github.io>.

## How it works

```
scripts/collect.py  →  src/data/site.json  →  Astro build  →  GitHub Pages
```

- **`scripts/collect.py`** pulls both accounts through the GitHub GraphQL and REST APIs:
  contribution totals and the daily calendar, pull requests, issues and reviews, then walks
  each repository for commits authored by that account. Addon data comes from
  `data/external.json`, which is edited by hand because CurseForge has no public API without
  a key and MCPEDL has none at all.
- **`src/data/site.json`** is committed, so every weekly update is a readable diff.
- **`/board/`** lists every open issue and pull request across both accounts. A real GitHub Projects
  board needs the `projects` permission, which this account does not have (writes return `FORBIDDEN`),
  so the same view is generated weekly instead.
- **Astro** renders static HTML. Filtering on `/contributions/` is ~60 lines of vanilla JS over
  the rendered rows — no framework, no client-side data fetch, works offline.

## Local development

```bash
python3 scripts/collect.py     # refresh data (needs the gh CLI, authenticated)
npm install
npm run dev                    # http://localhost:4321
npm run build                  # static output in dist/
```

## Automation

`.github/workflows/collect.yml` runs every Sunday at 03:00 UTC (08:30 IST): collect, commit
`src/data/site.json`, build, deploy. `.github/workflows/deploy.yml` builds and deploys on any
push to `main`.

## Notes

- Private and restricted contributions appear only as aggregate counts, never as titles.
- The bot account's activity is a separate, filterable source rather than mixed into the main list.
- Download counts on `/addons/` are manual and carry the date they were last checked.
