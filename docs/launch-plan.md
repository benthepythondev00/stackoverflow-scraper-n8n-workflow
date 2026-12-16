# Launch week: Stack Overflow Question Monitor with n8n, Google Sheets and Slack (github)

Date: 2026-12-16

## Day 1

- Engine job publishes `benthepythondev00/stackoverflow-scraper-n8n-workflow`, pushes the verified bundle, creates the `v1.0.0` release for the GitHub Action, reads back the raw README, workflow JSON and `action.yml`, and records the asset in `ecosystem_dist`.
- Engine job adds repository topics for `n8n`, `n8n-workflow`, `stackoverflow`, `stack-exchange`, `apify`, `developer-tools`, `q-and-a`, `question-monitor`, `github-actions` and `workflow-automation`.

## Day 2-3

- Engine job reads GitHub repository traffic (views, clones), stars, forks and release downloads for `stackoverflow-scraper-n8n-workflow`.
- Draft for Ben only: one short factual reply in an n8n community or Stack Overflow thread where someone asks for Stack Overflow question monitoring, unanswered-question alerts or an n8n Stack Exchange workflow, disclosing authorship and linking the repository. No unsolicited posts and no n8n template submission, since Ben skipped n8n template submissions on 2026-10-06.
- Engine job watches Apify Actor runs for `stackoverflow-scraper` and refreshes the real-run example and README run date after later successful runs.

## Day 4-7

- Engine job compares the Apify Actor run count for `stackoverflow-scraper` with the day 1 baseline (143 total runs, 27 successful runs in the last 30 days, 1 monthly user, last run on 2026-11-24) to check for referral runs.
- Engine job refreshes `data/actor.json` if Apify pricing or metadata drifts.
- Engine job answers any GitHub issue with setup problems and fixes the workflow JSON if a real import error is reported.

## Measure

- GitHub repository views: at least 50 by day 7
- GitHub clones and release downloads: at least 10 by day 7
- New Apify runs for `stackoverflow-scraper`: at least 1 attributable to the repository by day 7
- Workflow import or CLI failures reported: 0 unresolved by day 7
