# Stack Overflow Question Monitor with n8n, Google Sheets and Slack

This repository contains an importable **n8n workflow** and a matching **GitHub Action** that run the [Stack Overflow Scraper](https://apify.com/benthepythondev/stackoverflow-scraper) Apify Actor, keep only unseen Stack Overflow or Stack Exchange questions for 30 days, flatten tags and answer state, and send a digest to Slack with optional Google Sheets rows. It is built for DevRel and developer support teams, technical writers, product managers and developer-tool founders watching questions, unanswered threads and documentation gaps.

The workflow runs with an Apify API token and n8n workflow static data. It needs no database, LLM key or separate scraping code. The Actor itself queries the public Stack Exchange API, so it needs no Stack Overflow login, cookie or API key.

## What is in this repository

- `workflows/stackoverflow-topic-monitor.json`: importable n8n workflow with sticky notes, a Set node for every search setting, 30-day only-new deduplication, score and answer filters, normalized question fields, a Slack digest and Google Sheets append.
- `action.yml` and `scripts/run_stackoverflow_questions.py`: composite GitHub Action and standard-library Python CLI that run the same Actor and write a JSON array of question rows plus a plain-text digest.
- `examples/real-run.json`: three real question rows from the live Actor run on 16 December 2026 for `asyncio` in the `python` tag sorted by `votes`. Rows include `multiprocessing vs multithreading vs asyncio` (score 400, 221,682 views, 13 answers, accepted answer) and `How does asyncio actually work?` (score 390, 119,171 views, 6 answers, no accepted answer).
- `examples/input-real-run.json`: the input used for the live run (`searchTerms: ["asyncio"]`, `site: stackoverflow`, `tagged: python`, `sort: votes`, `maxPerTerm: 3`).
- `data/actor.json`: snapshot of the public Apify Store metadata and pricing events.
- `tests/`: offline tests for the workflow JSON, the Code node logic, the runner CLI and the published bundle.
- `docs/listing-research.md` and `docs/launch-plan.md`: listing research and launch notes.

## Quick start in n8n

1. Create an n8n **HTTP Request** credential of type **Header Auth**. Set the header name to `Authorization` and the value to `Bearer YOUR_APIFY_TOKEN` (the full header looks like `Authorization: Bearer YOUR_APIFY_TOKEN`). Never put a token in the workflow JSON.
2. In n8n, create a new workflow, choose **Import from File** and select `workflows/stackoverflow-topic-monitor.json`.
3. Open **Set search settings** and edit the search values. The defaults search `asyncio, pandas merge` on `stackoverflow`, filter to the `python` tag, sort by relevance, keep up to 10 questions per term, apply `minScore` 0, leave `onlyUnanswered` false and leave the Slack webhook placeholder to replace.
4. Select your Header Auth credential on **Run Stack Overflow Scraper**.
5. Replace the Slack webhook URL in **Set search settings** and the Google Sheet ID on **Append to Google Sheets**. Disable either destination node if you only need one.
6. Click **Execute workflow** once to confirm rows, then activate **Daily schedule**.

If no questions are returned, or every returned question was seen in the last 30 days, or every row is removed by `minScore` or `onlyUnanswered`, the Code node returns no items and the Slack and Sheets nodes are skipped.

## Search settings

| Setting | Default | What it does |
|---|---|---|
| `searchTerms` | `asyncio, pandas merge` | Comma-separated keywords. Each term is sent to the Actor as a separate `searchTerms` array entry. |
| `site` | `stackoverflow` | Stack Exchange site slug, for example `stackoverflow`, `serverfault`, `superuser`, `askubuntu`, `datascience` or `math`. |
| `tagged` | `python` | Restricts results to a tag. Leave empty for no tag filter. |
| `sort` | `relevance` | Result ordering: `relevance`, `votes`, `activity` or `creation`. |
| `maxPerTerm` | `10` | Maximum questions returned per search term. Accepts 1 to 100. Keep it small for a daily monitor. |
| `minScore` | `0` | Drops questions whose score is below this value. Set it to `-1000` or similar to include downvoted questions. |
| `onlyUnanswered` | `false` | When true, keeps only questions with zero answers. |
| `slackWebhookUrl` | placeholder | Slack incoming webhook used by **Send Slack digest**. |

The workflow sends `searchTerms`, `site`, `tagged`, `sort` and `maxPerTerm` to the Actor input schema. `minScore` and `onlyUnanswered` are applied in the Code node after the Actor returns rows.

## Output fields

Each new question becomes one row with these fields:

| Field | Example |
|---|---|
| `question_id` | `27435284` |
| `title` | `multiprocessing vs multithreading vs asyncio` |
| `question_url` | `https://stackoverflow.com/questions/27435284/multiprocessing-vs-multithreading-vs-asyncio` |
| `site` | `stackoverflow` |
| `tags` | `["python", "multithreading", "python-3.x", "multiprocessing", "python-asyncio"]` |
| `tags_text` | `python, multithreading, python-3.x, multiprocessing, python-asyncio` |
| `score` | `400` |
| `view_count` | `221682` |
| `answer_count` | `13` |
| `is_answered` | `true` |
| `has_accepted_answer` | `true` |
| `unanswered` | `false` (`true` when `answer_count` is 0) |
| `asker` | `user3654650` |
| `asker_reputation` | `6433` |
| `created_date` | `2014-12-12` |
| `last_activity_date` | `2024-11-10` |
| `query` | `asyncio` |

The Slack digest lists the new questions sorted by score and then views with score, views, answer count, accepted or unanswered state, tags, asker, reputation, creation date and question link. Google Sheets receives one flattened row per new question.

## GitHub Action

The same repository ships a composite GitHub Action for scheduled or CI runs without n8n:

```yaml
name: Stack Overflow topic monitor

on:
  schedule:
    - cron: "0 8 * * 1-5"
  workflow_dispatch:

jobs:
  stackoverflow-monitor:
    runs-on: ubuntu-latest
    steps:
      - uses: benthepythondev00/stackoverflow-scraper-n8n-workflow@v1.0.0
        with:
          apify_token: ${{ secrets.APIFY_TOKEN }}
          search_terms: "asyncio, pandas merge"
          site: "stackoverflow"
          tagged: "python"
          sort: "votes"
          max_per_term: "10"
          min_score: "0"
          only_unanswered: "false"
          output_path: "stackoverflow-questions.json"
```

The Action writes the JSON array to `output_path` and exposes three outputs: `count`, `digest` and `output_path`. Use the digest in a Slack or email step.

Run the same runner locally with Python 3.9 or newer:

```bash
APIFY_TOKEN=your_token python3 scripts/run_stackoverflow_questions.py \
  --search-terms "asyncio, pandas merge" \
  --tagged python \
  --sort votes \
  --max-per-term 10 \
  --min-score 0 \
  --output stackoverflow-questions.json
```

Add `--only-unanswered` to keep only zero-answer questions and `--dry-run` to print the Actor input without making a request.

## Cost

The workflow and runner code are MIT licensed and free. Apify bills the Actor separately under pay-per-event pricing. Every run charges a start event plus the per-result event for each question the Actor saves to its dataset.

As of 16 December 2026, the Apify Store page listed the Actor from `$1.20 per 1,000 results`, and the Free plan event prices were `$0.00005` per run start and `$0.0015` per saved question (about `$1.50` per 1,000 questions plus the start event). Higher Apify plans carry lower per-result event prices. A run returning 100 questions therefore costs about `$0.15` plus the start event and platform usage. Check the [Actor page](https://apify.com/benthepythondev/stackoverflow-scraper) for current rates before your first paid run.

Both the n8n deduplication and the `minScore` and `onlyUnanswered` filters run after the Actor returns rows, so a scheduled run still pays for every question the Actor saves, including questions seen on an earlier day or removed by a filter. Narrow `searchTerms`, `tagged` and `maxPerTerm` to keep runs small.

## Data licence and attribution

The Actor reads the public Stack Exchange API, which needs no key. Content on Stack Overflow and the Stack Exchange Network is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The [Stack Overflow API Terms of Use](https://stackoverflow.com/legal/api-terms-of-use) require applications to indicate visually that the Stack Exchange Network is the source of the content provided through the API, and the [Public Network Terms of Service](https://stackapps.com/legal/terms-of-service/public) require appropriate attribution. Preserve the returned `question_url`, `asker`, `site` and `title` fields, and say that content comes from Stack Overflow or the Stack Exchange Network when you share or publish digests. This repository is an independent automation package and is not affiliated with or endorsed by Stack Overflow or the Stack Exchange Network.

## Compared with other n8n and GitHub options

| Option | What it offers | How this repository differs |
|---|---|---|
| [n8n-code/n8n-nodes-stackexchange](https://github.com/n8n-code/n8n-nodes-stackexchange) | Auto-generated npm community node (`@n8n-dev/n8n-nodes-stackexchange`) with 100+ raw Stack Exchange API operations; MIT; 0 stars. | Requires installing a community node and building the search, filter and delivery steps yourself. Ours is a single importable workflow with no community node, 30-day question dedupe, score and unanswered filters, Slack digest and a tested GitHub Action. |
| [abdulrahmanhenedy/daily-seo-discussion-radar](https://github.com/abdulrahmanhenedy/daily-seo-discussion-radar) | Daily n8n workflow for LinkedIn, Reddit and Stack Exchange discussions with OpenRouter AI enrichment, Firecrawl hydration, Google Sheets, Notion and email digest; MIT; 1 star. | Requires accounts and keys for Firecrawl, Apify, OpenRouter, Notion and email, and treats Stack Exchange as one source among several. Ours needs one Apify token, focuses on Stack Overflow questions and ships zero-database dedupe plus a GitHub Action. |
| [sian.agency/stack-exchange-scraper](https://apify.com/sian.agency/stack-exchange-scraper) | Apify Actor for questions and full answer threads, from `$1.30` per 1,000 extracted questions; 37 total users, 8 monthly; no ratings. | Actor only, no workflow or Action package. Ours wraps the `$1.20` per 1,000 result `benthepythondev` Actor with dedupe, filters, Slack and Sheets delivery. |
| [logiover/stack-exchange-questions-scraper](https://apify.com/logiover/stack-exchange-questions-scraper) | Apify Actor for questions by tag with a 14-column flat schema, from `$3.50` per 1,000 results; 175 total users, 2 monthly; no ratings. | Tag-only search and no workflow package. Ours supports multiple comma-separated search terms, site and sort settings, dedupe, Slack digest and Google Sheets rows. |
| [scrapemint/stackoverflow-lead-monitor](https://apify.com/scrapemint/stackoverflow-lead-monitor) | Apify Actor that watches tags and keywords with its own cross-run dedupe, `$15.00` per 1,000 lead matches; 7 total users, 0 monthly; 4.52 stars from 2 reviews. | Built for lead monitoring at `$15.00` per 1,000 matches with no n8n workflow or Action. Ours adds the automation package, unanswered and score filters, and a public GitHub Action release around a lower per-question price. |

## FAQ

**How do I get daily alerts for new Stack Overflow questions in n8n?** Import `workflows/stackoverflow-topic-monitor.json`, add an Apify token in a Header Auth credential, set your `searchTerms` and `tagged` tag in **Set search settings**, and activate **Daily schedule**. The workflow keeps unseen question IDs for 30 days and sends new questions to Slack, Google Sheets or both.

**Is there an n8n workflow for Stack Overflow with only-new deduplication?** Yes. The Code node stores seen `question_id` values in n8n workflow static data for 30 days, so no database is needed. Repeated questions are skipped and older IDs expire so a question may alert again after 30 days.

**Can I search multiple keywords or a tag at once?** Yes. Put a comma-separated list in `searchTerms` such as `asyncio, pandas merge`, and optionally set `tagged` to a tag such as `python`. Each term is searched separately and duplicate question IDs across terms are returned once.

**Can I filter to unanswered questions or a minimum score?** Yes. Set `onlyUnanswered` to true to keep only questions with zero answers, and raise `minScore` to drop low-score questions. Both settings are applied in the Code node and the runner CLI.

**Can I search another Stack Exchange site?** Yes. Set `site` to a slug such as `serverfault`, `superuser`, `askubuntu`, `datascience` or `math`, and the results carry that `site` value.

**Can I run the Stack Overflow Scraper from GitHub Actions?** Yes. The composite Action in `action.yml` wraps the standard-library runner, takes the same search and filter settings, writes the JSON rows and exposes `count`, `digest` and `output_path` outputs.

**How much does the Stack Overflow Scraper cost per run?** The workflow and Action code are free. Apify bills pay-per-event pricing: on 16 December 2026 the Free plan prices were `$0.00005` per run start and `$0.0015` per saved question, and the Store page listed the Actor from `$1.20` per 1,000 results. Deduplication and filters run after the Actor saves rows, so keep `maxPerTerm` small.

**Do I need a Stack Exchange API key or Stack Overflow login?** No. The Actor uses the public Stack Exchange API with no key, cookie or login. You only need an Apify API token to run the Actor.
