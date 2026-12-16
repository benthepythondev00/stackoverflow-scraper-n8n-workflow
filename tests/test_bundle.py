#!/usr/bin/env python3
"""Offline tests for the n8n workflow, GitHub Action runner and published bundle."""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW_PATH = ROOT / "workflows" / "stackoverflow-topic-monitor.json"
ACTOR_URL = "https://apify.com/benthepythondev/stackoverflow-scraper"
RUNNER_PATH = ROOT / "scripts" / "run_stackoverflow_questions.py"


def load_runner():
    spec = importlib.util.spec_from_file_location("run_stackoverflow_questions", RUNNER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class WorkflowBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = json.loads(WORKFLOW_PATH.read_text(encoding="utf-8"))
        cls.nodes = {node["name"]: node for node in cls.workflow["nodes"]}
        cls.runner = load_runner()

    def test_workflow_shape(self):
        self.assertEqual(
            self.workflow["name"],
            "Send new Stack Overflow questions digest to Slack and Sheets",
        )
        self.assertFalse(self.workflow["active"])
        self.assertEqual(self.workflow["settings"]["executionOrder"], "v1")
        expected = {
            "Daily schedule",
            "Set search settings",
            "Run Stack Overflow Scraper",
            "Keep new questions and build digest",
            "Send Slack digest",
            "Split question rows",
            "Append to Google Sheets",
        }
        self.assertTrue(expected.issubset(self.nodes))
        self.assertEqual(
            self.workflow["connections"]["Daily schedule"]["main"][0][0]["node"],
            "Set search settings",
        )
        self.assertEqual(
            self.workflow["connections"]["Set search settings"]["main"][0][0]["node"],
            "Run Stack Overflow Scraper",
        )
        self.assertEqual(
            self.workflow["connections"]["Run Stack Overflow Scraper"]["main"][0][0]["node"],
            "Keep new questions and build digest",
        )
        targets = [
            row["node"]
            for row in self.workflow["connections"]["Keep new questions and build digest"]["main"][0]
        ]
        self.assertEqual(targets, ["Send Slack digest", "Split question rows"])
        self.assertEqual(
            self.workflow["connections"]["Split question rows"]["main"][0][0]["node"],
            "Append to Google Sheets",
        )

    def test_notes_and_no_embedded_credentials(self):
        notes = [node for node in self.workflow["nodes"] if node["type"] == "n8n-nodes-base.stickyNote"]
        self.assertGreaterEqual(len(notes), 4)
        all_text = json.dumps(self.workflow)
        self.assertIn(ACTOR_URL, all_text)
        self.assertNotIn('"credentials"', all_text)
        self.assertNotIn("apify_api_", all_text)
        self.assertIn("Authorization: Bearer YOUR_APIFY_TOKEN", all_text)
        for node in self.workflow["nodes"]:
            self.assertIn("position", node)
            self.assertIn("typeVersion", node)

    def test_set_node_matches_actor_inputs(self):
        assignments = {
            row["name"]: row
            for row in self.nodes["Set search settings"]["parameters"]["assignments"]["assignments"]
        }
        expected = {
            "searchTerms": "string",
            "site": "string",
            "tagged": "string",
            "sort": "string",
            "maxPerTerm": "number",
            "minScore": "number",
            "onlyUnanswered": "boolean",
            "slackWebhookUrl": "string",
        }
        for name, value_type in expected.items():
            self.assertIn(name, assignments)
            self.assertEqual(assignments[name]["type"], value_type)

    def test_http_node_maps_inputs_to_actor(self):
        params = self.nodes["Run Stack Overflow Scraper"]["parameters"]
        self.assertEqual(
            params["url"],
            "https://api.apify.com/v2/acts/benthepythondev~stackoverflow-scraper/run-sync-get-dataset-items",
        )
        self.assertEqual(params["method"], "POST")
        self.assertEqual(params["authentication"], "genericCredentialType")
        self.assertEqual(params["genericAuthType"], "httpHeaderAuth")
        body = params["body"]
        self.assertTrue(body.startswith("={{ JSON.stringify("))
        for field in ("searchTerms", "site", "tagged", "sort", "maxPerTerm"):
            self.assertIn(field, body)

    def test_code_node_harness(self):
        proc = subprocess.run(
            ["node", str(ROOT / "tests" / "workflow_code_harness.mjs")],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        self.assertIn("all checks passed", proc.stdout)

    def test_runner_build_and_parse(self):
        payload = self.runner.build_input(
            search_terms="asyncio, pandas merge",
            site="stackoverflow",
            tagged="python",
            sort="votes",
            max_per_term=3,
        )
        self.assertEqual(
            payload,
            {
                "searchTerms": ["asyncio", "pandas merge"],
                "site": "stackoverflow",
                "sort": "votes",
                "maxPerTerm": 3,
                "tagged": "python",
            },
        )
        no_tag = self.runner.build_input(search_terms=["asyncio"], max_per_term=5)
        self.assertEqual(no_tag, {"searchTerms": ["asyncio"], "site": "stackoverflow", "sort": "relevance", "maxPerTerm": 5})
        for bad in (
            {"search_terms": ""},
            {"search_terms": " , "},
            {"search_terms": []},
            {"search_terms": "x" * 201},
            {"search_terms": ["asyncio"], "site": "stack overflow"},
            {"search_terms": ["asyncio"], "site": "stack/overflow"},
            {"search_terms": ["asyncio"], "tagged": "x" * 51},
            {"search_terms": ["asyncio"], "sort": "newest"},
            {"search_terms": ["asyncio"], "max_per_term": 0},
            {"search_terms": ["asyncio"], "max_per_term": 101},
            {"search_terms": ["asyncio"], "max_per_term": "abc"},
            {"search_terms": ["asyncio"], "max_per_term": True},
        ):
            with self.assertRaises(ValueError):
                self.runner.build_input(**bad)
        rows = [
            {
                "question_id": 10,
                "title": "Answered question",
                "link": "https://stackoverflow.com/questions/10/answered-question",
                "tags": [" Python", "Asyncio ", ""],
                "score": 50,
                "view_count": 1000,
                "answer_count": 2,
                "is_answered": True,
                "has_accepted_answer": False,
                "created_date": "2024-01-02",
                "last_activity_date": "2024-02-03",
                "query": "asyncio",
            },
            {"status": "no_results"},
            {"name": ""},
            {
                "question_id": 20,
                "title": "",
                "link": "https://stackoverflow.com/questions/20/unanswered",
                "score": 5,
                "view_count": 40,
                "answer_count": 0,
                "is_answered": False,
                "has_accepted_answer": False,
            },
            {
                "question_id": 30,
                "title": "Downvoted question",
                "link": "https://stackoverflow.com/questions/30/downvoted",
                "score": -3,
                "view_count": 5000,
                "answer_count": 0,
            },
        ]
        questions = self.runner.parse_questions(rows)
        self.assertEqual([row["question_id"] for row in questions], ["10", "20"])
        answered = questions[0]
        self.assertEqual(answered["tags"], ["Python", "Asyncio"])
        self.assertEqual(answered["tags_text"], "Python, Asyncio")
        self.assertEqual(answered["site"], "stackoverflow")
        self.assertFalse(answered["has_accepted_answer"])
        self.assertFalse(answered["unanswered"])
        self.assertEqual(answered["question_url"], "https://stackoverflow.com/questions/10/answered-question")
        unanswered = questions[1]
        self.assertEqual(unanswered["title"], "Untitled question")
        self.assertEqual(unanswered["asker"], "Unknown user")
        self.assertTrue(unanswered["unanswered"])
        wrapped = self.runner.parse_questions({"data": [rows[2]]})
        self.assertEqual(len(wrapped), 0)
        unanswered_only = self.runner.parse_questions(rows, only_unanswered=True)
        self.assertEqual([row["question_id"] for row in unanswered_only], ["20"])
        scored = self.runner.parse_questions(rows, min_score=10)
        self.assertEqual([row["question_id"] for row in scored], ["10"])
        self.assertEqual(len(self.runner.parse_questions({"data": [rows[0]]})), 1)
        self.assertEqual(self.runner.parse_questions({"data": rows}, default_site="serverfault")[0]["site"], "serverfault")

    def test_runner_format_digest(self):
        rows = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))
        questions = self.runner.parse_questions(rows)
        self.assertEqual(len(questions), 3)
        scope = self.runner.build_scope(
            {"searchTerms": ["asyncio"], "tagged": "python", "site": "stackoverflow"}
        )
        self.assertEqual(scope, "asyncio | tag python | stackoverflow")
        digest = self.runner.format_digest(questions, scope)
        self.assertIn("Stack Overflow questions: 3 new questions (asyncio | tag python | stackoverflow)", digest)
        self.assertIn("multiprocessing vs multithreading vs asyncio", digest)
        self.assertIn("400 score | 221,682 views | 13 answers | accepted answer", digest)
        self.assertIn("How does asyncio actually work?", digest)
        self.assertIn("390 score | 119,171 views | 6 answers | no accepted answer", digest)
        self.assertIn("user3654650 (rep 6,433) | asked 2014-12-12", digest)
        self.assertIn("https://stackoverflow.com/questions/27435284/multiprocessing-vs-multithreading-vs-asyncio", digest)
        self.assertIn(ACTOR_URL, digest)
        single = self.runner.format_digest([questions[0]])
        self.assertIn("Stack Overflow questions: 1 new question", single)
        self.assertIn("Stack Overflow questions: 0 new questions", self.runner.format_digest([]))

    def test_cli_dry_run(self):
        proc = subprocess.run(
            [
                sys.executable, str(RUNNER_PATH), "--dry-run",
                "--search-terms", "asyncio, pandas merge", "--tagged", "python",
                "--sort", "votes", "--max-per-term", "7", "--min-score", "2",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(
            data["input"],
            {
                "searchTerms": ["asyncio", "pandas merge"],
                "site": "stackoverflow",
                "sort": "votes",
                "maxPerTerm": 7,
                "tagged": "python",
            },
        )
        self.assertEqual(data["filters"], {"minScore": 2, "onlyUnanswered": False})

    def _serve(self, handler_cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server

    def test_cli_against_mock_apify_endpoint(self):
        captured = {}
        rows = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                captured["path"] = self.path
                captured["auth"] = self.headers.get("Authorization")
                captured["probe"] = self.headers.get("X-IE-Probe")
                captured["body"] = json.loads(self.rfile.read(length).decode("utf-8"))
                payload = json.dumps(rows).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = self._serve(Handler)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out_path = pathlib.Path(tmp) / "questions.json"
                gh_path = pathlib.Path(tmp) / "github-output.txt"
                env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
                proc = subprocess.run(
                    [
                        sys.executable, str(RUNNER_PATH),
                        "--token", "test-token",
                        "--endpoint", f"http://127.0.0.1:{server.server_port}/run-sync-get-dataset-items",
                        "--search-terms", "asyncio, pandas merge",
                        "--tagged", "python",
                        "--sort", "votes",
                        "--max-per-term", "3",
                        "--output", str(out_path),
                        "--github-output", str(gh_path),
                        "--probe",
                    ],
                    cwd=ROOT,
                    text=True,
                    capture_output=True,
                    timeout=60,
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(captured["auth"], "Bearer test-token")
                self.assertEqual(captured["probe"], "1")
                self.assertIn("timeout=300", captured["path"])
                self.assertEqual(
                    captured["body"],
                    {
                        "searchTerms": ["asyncio", "pandas merge"],
                        "site": "stackoverflow",
                        "sort": "votes",
                        "maxPerTerm": 3,
                        "tagged": "python",
                    },
                )
                written = json.loads(out_path.read_text(encoding="utf-8"))
                self.assertEqual(len(written), 3)
                self.assertEqual(written[0]["question_id"], "27435284")
                gh_text = gh_path.read_text(encoding="utf-8")
                self.assertIn("count=3", gh_text)
                self.assertIn("output_path=", gh_text)
                self.assertIn("SO_EOF", gh_text)
        finally:
            server.shutdown()
            server.server_close()

    def test_cli_reports_http_failure(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                payload = b'{"error":{"message":"actor failed"}}'
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = self._serve(Handler)
        try:
            proc = subprocess.run(
                [
                    sys.executable, str(RUNNER_PATH),
                    "--token", "test-token",
                    "--endpoint", f"http://127.0.0.1:{server.server_port}/run-sync-get-dataset-items",
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("HTTP 500", proc.stderr)
        finally:
            server.shutdown()
            server.server_close()

    def test_committed_real_run_and_snapshot(self):
        rows = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 3)
        required = {
            "question_id", "title", "link", "site", "tags", "score", "view_count",
            "answer_count", "is_answered", "has_accepted_answer", "created_date",
            "last_activity_date", "asker", "asker_reputation", "query",
        }
        for row in rows:
            self.assertTrue(required.issubset(row), required - set(row))
            self.assertNotEqual(row.get("status"), "no_results")
        titles = {row["title"] for row in rows}
        self.assertIn("multiprocessing vs multithreading vs asyncio", titles)
        self.assertIn("How does asyncio actually work?", titles)
        self.assertIn("Simplest async/await example possible in Python", titles)
        input_data = json.loads((ROOT / "examples" / "input-real-run.json").read_text(encoding="utf-8"))
        self.assertEqual(
            input_data,
            {"searchTerms": ["asyncio"], "site": "stackoverflow", "tagged": "python", "sort": "votes", "maxPerTerm": 3},
        )
        snapshot = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"], "benthepythondev/stackoverflow-scraper")
        self.assertEqual(snapshot["actor_id"], "InnhqfWXKKygZigT3")
        self.assertEqual(snapshot["store_url"], ACTOR_URL)
        prices = {event["event"]: event["price_usd"] for event in snapshot["pricing_events"]}
        self.assertIn("apify-default-dataset-item", prices)
        self.assertEqual(prices["apify-default-dataset-item"], 0.0015)
        self.assertEqual(prices["apify-actor-start"], 5e-05)

    def test_docs_and_metadata(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("n8n", readme)
        self.assertIn(ACTOR_URL, readme)
        self.assertIn("Import from File", readme)
        self.assertIn("Authorization: Bearer", readme)
        self.assertIn("GitHub Action", readme)
        self.assertIn("FAQ", readme)
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("n8n", llms)
        self.assertIn(ACTOR_URL, llms)
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        self.assertIn("using: composite", action)
        self.assertIn("apify_token", action)
        self.assertIn("github.action_path", action)
        self.assertIn("search_terms", action)
        self.assertIn("output_path", action)
        listing = (ROOT / "docs" / "listing-research.md").read_text(encoding="utf-8")
        for heading in ("# Listing research:", "## Search terms", "## Rivals", "## Applied", "## Feature baseline", "## AI search"):
            self.assertIn(heading, listing)
        launch = (ROOT / "docs" / "launch-plan.md").read_text(encoding="utf-8")
        for heading in ("# Launch week:", "## Day 1", "## Day 2-3", "## Day 4-7", "## Measure"):
            self.assertIn(heading, launch)
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for bad in ("github.io", "stripe.com", "gumroad.com", "rapidapi.com", "paypal.com", "lemonsqueezy", "apify_api_"):
                self.assertNotIn(bad, text.lower(), f"{bad} in {path.relative_to(ROOT)}")
            if path.suffix != ".json":
                self.assertNotIn("\u2014", text, f"em dash in {path.relative_to(ROOT)}")
                self.assertNotIn("\u2013", text, f"en dash in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
