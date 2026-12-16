#!/usr/bin/env python3
"""Run the Stack Overflow Scraper Apify Actor and save question rows plus a digest.

Standard library only. Used by the GitHub Action and usable as a CLI.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

DEFAULT_ENDPOINT = (
    "https://api.apify.com/v2/acts/"
    "benthepythondev~stackoverflow-scraper/run-sync-get-dataset-items"
)
ACTOR_URL = "https://apify.com/benthepythondev/stackoverflow-scraper"
SORT_VALUES = ("relevance", "votes", "activity", "creation")
SITE_RE = re.compile(r"^[a-z0-9.-]+$")


def env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise SystemExit(f"{name} must be an integer, got {raw!r}") from exc


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def clean(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def to_int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def parse_terms(search_terms: object) -> list[str]:
    raw = search_terms if isinstance(search_terms, list) else str(search_terms or "").split(",")
    terms = [clean(term) for term in raw if clean(term)]
    if not terms:
        raise ValueError("at least one search term is required")
    for term in terms:
        if len(term) > 200:
            raise ValueError("each search term must be 200 characters or fewer")
    return terms


def build_input(
    *,
    search_terms: object,
    site: str = "stackoverflow",
    tagged: str = "",
    sort: str = "relevance",
    max_per_term: int = 10,
) -> dict:
    terms = parse_terms(search_terms)
    site_clean = clean(site).lower() or "stackoverflow"
    if not SITE_RE.match(site_clean):
        raise ValueError("site must be a Stack Exchange site slug such as stackoverflow")
    tagged_clean = clean(tagged)
    if len(tagged_clean) > 50:
        raise ValueError("tagged must be 50 characters or fewer")
    sort_clean = clean(sort).lower() or "relevance"
    if sort_clean not in SORT_VALUES:
        raise ValueError("sort must be one of: " + ", ".join(SORT_VALUES))
    if isinstance(max_per_term, bool):
        raise ValueError("max_per_term must be an integer between 1 and 100")
    try:
        limit = int(max_per_term)
    except (TypeError, ValueError) as exc:
        raise ValueError("max_per_term must be an integer between 1 and 100") from exc
    if not 1 <= limit <= 100:
        raise ValueError("max_per_term must be between 1 and 100")
    payload: dict = {
        "searchTerms": terms,
        "site": site_clean,
        "sort": sort_clean,
        "maxPerTerm": limit,
    }
    if tagged_clean:
        payload["tagged"] = tagged_clean
    return payload


def normalize_question(row: dict, default_site: str = "stackoverflow") -> dict:
    tags = [clean(tag) for tag in (row.get("tags") or []) if clean(tag)]
    answer_count = to_int(row.get("answer_count"))
    return {
        "question_id": clean(row.get("question_id")),
        "title": clean(row.get("title")) or "Untitled question",
        "question_url": clean(row.get("link")),
        "site": clean(row.get("site")) or default_site,
        "tags": tags,
        "tags_text": ", ".join(tags),
        "score": to_int(row.get("score")),
        "view_count": to_int(row.get("view_count")),
        "answer_count": answer_count,
        "is_answered": row.get("is_answered") is True,
        "has_accepted_answer": row.get("has_accepted_answer") is True,
        "unanswered": answer_count == 0,
        "asker": clean(row.get("asker")) or "Unknown user",
        "asker_reputation": to_int(row.get("asker_reputation")),
        "created_date": clean(row.get("created_date")),
        "last_activity_date": clean(row.get("last_activity_date")),
        "query": clean(row.get("query")),
    }


def parse_questions(
    response: object,
    *,
    min_score: int = 0,
    only_unanswered: bool = False,
    default_site: str = "stackoverflow",
) -> list[dict]:
    """Accept the dataset JSON array, a single item, or a wrapped data object."""
    rows: object = response
    if isinstance(response, dict) and isinstance(response.get("data"), list):
        rows = response["data"]
    if isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list):
        return []
    questions = []
    for row in rows:
        if not isinstance(row, dict) or row.get("status") == "no_results":
            continue
        if not clean(row.get("question_id") or row.get("link")):
            continue
        question = normalize_question(row, default_site)
        if question["score"] < min_score:
            continue
        if only_unanswered and question["answer_count"] > 0:
            continue
        questions.append(question)
    questions.sort(key=lambda item: (-item["score"], -item["view_count"], item["title"].lower()))
    return questions


def format_digest(questions: list[dict], scope: str = "") -> str:
    plural = "question" if len(questions) == 1 else "questions"
    header = f"Stack Overflow questions: {len(questions)} new {plural}"
    if scope:
        header += f" ({scope})"
    if not questions:
        return f"{header}\n\nPowered by {ACTOR_URL}"
    lines = []
    for index, question in enumerate(questions, start=1):
        answer_count = question.get("answer_count", 0)
        flags = " | ".join(
            [
                f"{question.get('score', 0)} score",
                f"{question.get('view_count', 0):,} views",
                f"{answer_count} {'answer' if answer_count == 1 else 'answers'}",
                "accepted answer"
                if question.get("has_accepted_answer")
                else ("unanswered" if question.get("unanswered") else "no accepted answer"),
            ]
        )
        who = f"{question.get('asker') or 'Unknown user'} (rep {question.get('asker_reputation', 0):,})"
        if question.get("created_date"):
            who += f" | asked {question['created_date']}"
        meta = " | ".join(
            part
            for part in (
                question.get("site") or "",
                f"tags: {question['tags_text']}" if question.get("tags_text") else "",
                who,
            )
            if part
        )
        lines.append(
            f"{index}. {question.get('title') or 'Untitled question'}\n{flags}\n{meta}\n{question.get('question_url') or ''}"
        )
    return f"{header}\n\n" + "\n\n".join(lines) + f"\n\nPowered by {ACTOR_URL}"


def request_questions(endpoint: str, payload: dict, token: str, *, probe: bool = False, timeout: int = 300) -> object:
    url = f"{endpoint}?timeout={timeout}&format=json&clean=true"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "stackoverflow-scraper-n8n-workflow/1.0",
    }
    if probe:
        headers["X-IE-Probe"] = "1"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout + 30) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify Actor request failed with HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify Actor request failed: {exc.reason}") from exc
    try:
        return json.loads(body) if body.strip() else []
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Apify Actor returned non-JSON output: {body[:200]}") from exc


def write_github_output(path: str, outputs: dict[str, str]) -> None:
    with open(path, "a", encoding="utf-8") as handle:
        for key, value in outputs.items():
            if "\n" in value:
                handle.write(f"{key}<<SO_EOF\n{value}\nSO_EOF\n")
            else:
                handle.write(f"{key}={value}\n")


def build_scope(payload: dict) -> str:
    parts = [", ".join(payload.get("searchTerms") or [])]
    if payload.get("tagged"):
        parts.append(f"tag {payload['tagged']}")
    if payload.get("site"):
        parts.append(str(payload["site"]))
    return " | ".join(part for part in parts if part)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Stack Overflow Scraper Actor and save question rows.")
    parser.add_argument("--token", default=os.environ.get("APIFY_TOKEN") or os.environ.get("SO_APIFY_TOKEN"))
    parser.add_argument("--search-terms", default=os.environ.get("SO_SEARCH_TERMS", "asyncio, pandas merge"))
    parser.add_argument("--site", default=os.environ.get("SO_SITE", "stackoverflow"))
    parser.add_argument("--tagged", default=os.environ.get("SO_TAGGED", "python"))
    parser.add_argument("--sort", default=os.environ.get("SO_SORT", "relevance"))
    parser.add_argument("--max-per-term", type=int, default=env_int("SO_MAX_PER_TERM", 10))
    parser.add_argument("--min-score", type=int, default=env_int("SO_MIN_SCORE", 0))
    parser.add_argument(
        "--only-unanswered",
        action="store_true",
        default=env_bool("SO_ONLY_UNANSWERED", False),
        help="Keep only questions with zero answers",
    )
    parser.add_argument("--output", default=os.environ.get("SO_OUTPUT_PATH", "stackoverflow-questions.json"))
    parser.add_argument("--github-output", default="")
    parser.add_argument("--endpoint", default=os.environ.get("SO_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--probe", action="store_true", help="Add the X-IE-Probe header for live QA checks")
    parser.add_argument("--dry-run", action="store_true", help="Print the Actor input and exit without a request")
    args = parser.parse_args(argv)

    try:
        payload = build_input(
            search_terms=args.search_terms,
            site=args.site,
            tagged=args.tagged,
            sort=args.sort,
            max_per_term=args.max_per_term,
        )
    except ValueError as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2

    filters = {"minScore": args.min_score, "onlyUnanswered": bool(args.only_unanswered)}
    if args.dry_run:
        print(json.dumps({"endpoint": args.endpoint, "input": payload, "filters": filters}, indent=2))
        return 0

    if not args.token:
        print("Set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2

    try:
        response = request_questions(args.endpoint, payload, args.token, probe=args.probe)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    questions = parse_questions(
        response,
        min_score=args.min_score,
        only_unanswered=args.only_unanswered,
        default_site=payload["site"],
    )
    scope = build_scope(payload)
    digest = format_digest(questions, scope)
    output_path = pathlib.Path(args.output)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(questions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(digest)
    print(f"\nSaved {len(questions)} question rows to {output_path}")
    if args.github_output:
        write_github_output(
            args.github_output,
            {"count": str(len(questions)), "digest": digest, "output_path": str(output_path)},
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
