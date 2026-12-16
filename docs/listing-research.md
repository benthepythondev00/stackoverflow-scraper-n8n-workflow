# Listing research: Stack Overflow Question Monitor with n8n, Google Sheets and Slack (github)

Date: 2026-12-16
Store: github

## Search terms

- `stackoverflow n8n`: rank before: not found of 4 (GitHub repository search `stackoverflow n8n workflow` returned 0 of 0 on 2026-12-16; n8n template search for `stackoverflow` returned 4 templates, none a Stack Overflow question monitor)
- `stack exchange n8n`: rank before: not found of 2 (GitHub repository search returned 2 results, both community node or multi-source workflows; n8n template search for `stack exchange` returned 1 unrelated FX workflow)
- `stack overflow scraper n8n`: rank before: not found of 0 (GitHub repository search 2026-12-16)
- `apify n8n workflow`: rank before: not found of 396 (GitHub repository search `apify n8n workflow` 2026-12-16; n8n template search `apify` returned 634 templates)
- `stackoverflow` in Apify Store: our Actor `benthepythondev/stackoverflow-scraper` rank before: #48 of 50 (Apify Store API search 2026-12-16)

## Rivals

- [n8n-code/n8n-nodes-stackexchange](https://github.com/n8n-code/n8n-nodes-stackexchange): npm community node `@n8n-dev/n8n-nodes-stackexchange` v1.0.1 with 100+ raw Stack Exchange API operations; free MIT; 0 stars, 0 open issues; leads with full CRUD coverage, requires installing a community node, paste an API key credential and build the workflow yourself.
- [abdulrahmanhenedy/daily-seo-discussion-radar](https://github.com/abdulrahmanhenedy/daily-seo-discussion-radar): daily n8n workflow for LinkedIn, Reddit and Stack Exchange discussions with OpenRouter AI, Firecrawl hydration, Notion, Google Sheets and email digest; free MIT; 1 star; leads with multi-source AI enrichment, requires Firecrawl, Apify, OpenRouter and Notion accounts.
- [Find reply-worthy Hacker News and Stack Overflow threads with GPT and Discord (n8n template 18980)](https://n8n.io/workflows/18980): official gallery template using GPT and Discord; free; 0 listed views; leads with a ready gallery template for reply hunting rather than a configurable keyword, tag, site and sort monitor.
- [sian.agency/stack-exchange-scraper](https://apify.com/sian.agency/stack-exchange-scraper): Apify Actor for questions and full answer threads, from `$1.30` per 1,000 extracted questions; 37 total users, 8 monthly, 95.8% runs succeeded, no ratings; leads with 30+ fields and URL/thread lookup, ships no n8n workflow or GitHub Action.
- [logiover/stack-exchange-questions-scraper](https://apify.com/logiover/stack-exchange-questions-scraper): Apify Actor for questions by tag with a 14-column flat schema, from `$3.50` per 1,000 results; 175 total users, 2 monthly, 100% runs succeeded, no ratings; leads with tag search across 170+ Stack Exchange sites, no workflow package.
- [scrapemint/stackoverflow-lead-monitor](https://apify.com/scrapemint/stackoverflow-lead-monitor): Apify Actor that watches tags and keywords with its own cross-run dedupe, `$15.00` per 1,000 lead matches; 7 total users, 0 monthly, 4.52 stars from 2 reviews; leads with a deduped lead feed, no n8n workflow or GitHub Action.

## Applied

- Title: `Stack Overflow Question Monitor with n8n, Google Sheets and Slack`
- Repository: `benthepythondev00/stackoverflow-scraper-n8n-workflow` with tag `v1.0.0` so the GitHub Action is usable as `uses: benthepythondev00/stackoverflow-scraper-n8n-workflow@v1.0.0`
- Headline: Importable n8n workflow and GitHub Action that run the Stack Overflow Scraper Apify Actor, keep unseen Stack Overflow or Stack Exchange questions for 30 days, flatten tags and answer state, and send a digest to Slack with optional Google Sheets rows.
- Description: Leads with the concrete output (question ID, title, question URL, site, tags, score, views, answer count, accepted and unanswered state, asker, reputation, dates, query), both delivery paths (n8n and GitHub Action), zero-database 30-day dedupe, score and unanswered filters and dated Apify cost facts. FAQ answers buyer questions about cost, dedupe, multiple terms, tags, credentials, filters and empty runs.
- Why: The existing n8n Stack Exchange option is a community CRUD node that requires an API key and manual workflow design, and the daily SEO radar is a multi-service AI pipeline built around LinkedIn and Reddit. No existing n8n workflow covers Stack Overflow question monitoring with question-ID dedupe, unanswered and score filters, Slack digest and Google Sheets rows. The closest dedicated Apify monitors cost `$3.50` to `$15.00` per 1,000 results and ship no workflow or Action.

## Feature baseline

- Scheduled execution: baseline (5 of 6 rivals); ours: yes, tested by `test_workflow_shape` and the Action cron example in README
- Structured question fields (title, URL, tags, score, views, answers, asker, dates): baseline (6 of 6 rivals); ours: yes, tested by `test_committed_real_run_and_snapshot` and `test_runner_build_and_parse`
- No Stack Exchange API key required: baseline (5 of 6 rivals; the n8n-code community node asks for an API key credential); ours: yes, no key or login appears in the workflow, tested by `test_notes_and_no_embedded_credentials`
- No LLM provider key required: baseline (4 of 6 rivals); ours: yes, no LLM key or provider appears in the bundle, checked by `test_docs_and_metadata`
- Apify Actor run over HTTP with one token: baseline (4 of 6 rivals; the n8n workflows call raw APIs directly); ours: yes, tested by `test_http_node_maps_inputs_to_actor` and `test_cli_against_mock_apify_endpoint`
- Slack or chat digest: differentiator (n8n template 18980 posts to Discord and the SEO radar emails; no Stack Overflow monitor package ships a Slack digest); ours: yes, configured in the workflow JSON and digest format tested by `test_code_node_harness`
- Duplicate prevention across runs with a stable question ID: differentiator (0 of 6 workflow options provide 30-day question-ID dedupe in the workflow; scrapemint actor dedupes inside its paid Actor); ours: yes, tested by `test_code_node_harness`
- Multiple comma-separated search terms in one run: differentiator (0 of 6 expose one comma-separated search field; logiover is tag-only); ours: yes, tested by `test_runner_build_and_parse` and `test_http_node_maps_inputs_to_actor`
- Unanswered-only and minimum-score filters in the automation layer: differentiator (0 of 6 workflow options provide them; scrapemint actor has a score floor on its Actor input); ours: yes, tested by `test_code_node_harness` and `test_runner_build_and_parse`
- Flat `tags_text` and `unanswered` fields for Google Sheets: differentiator (0 of 6 workflow options); ours: yes, tested by `test_code_node_harness` and `test_runner_build_and_parse`
- GitHub Action plus release in the same package: differentiator (0 of 6 rivals); ours: yes, tested by `test_docs_and_metadata` and published as tag `v1.0.0`
- Answer body retrieval: differentiator (sian.agency, ryanclinton); ours: no (the Actor returns question metadata and engagement signals, and the question link opens the full thread)
- Direct Stack Exchange CRUD node operations: differentiator (n8n-code community node only); ours: no

## AI search (GEO/AEO)

- "How do I get daily alerts for new Stack Overflow questions in n8n?": answered by the README "Quick start in n8n" steps and the workflow sticky note.
- "Is there an n8n workflow for Stack Overflow with only-new deduplication?": answered by the README intro and FAQ "Is there an n8n workflow for Stack Overflow with only-new deduplication?".
- "Can I filter Stack Overflow questions to unanswered threads or a minimum score?": answered by the README "Search settings" table and FAQ "Can I filter to unanswered questions or a minimum score?".
- "Can I search multiple keywords or a tag on Stack Overflow in one n8n run?": answered by the README "Search settings" table and FAQ "Can I search multiple keywords or a tag at once?".
- "Can I run the Stack Overflow Scraper from GitHub Actions?": answered by the README "GitHub Action" section and `action.yml`.
- "How much does the Stack Overflow Scraper cost per run?": answered by the README "Cost" section with dated Free plan event prices and the Actor page link.
- "Do I need a Stack Exchange API key or Stack Overflow login?": answered by the README FAQ "Do I need a Stack Exchange API key or Stack Overflow login?".

## Rank after live

(day 7 and day 30 reads are appended here by the engine)
