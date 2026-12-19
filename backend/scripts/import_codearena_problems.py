r"""
Extensible validated bulk importer for KHARIZENT AI CodeArena problem packs (JSON / JSONL).

Supports scaling CodeArena beyond the built-in 102 original problems to 1,000+ appropriately
licensed problems without adding duplicate fillers or executing untrusted code.

Usage (dry-run validation by default):
  cd backend
  .\.venv\Scripts\python.exe scripts\import_codearena_problems.py --input pack.json
  .\.venv\Scripts\python.exe scripts\import_codearena_problems.py --input pack.jsonl --apply
"""

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.database.mongodb import MongoDBManager  # noqa: E402
from app.services.codearena_data import (  # noqa: E402
    BUILTIN_CODEARENA_PROBLEMS,
    CodeArenaProblemSchema,
    compute_problem_fingerprint,
)


def load_pack(path: Path) -> List[Dict[str, Any]]:
    raw_text = path.read_text(encoding="utf-8").strip()
    if not raw_text:
        return []
    if path.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in raw_text.splitlines() if line.strip()]
    parsed = json.loads(raw_text)
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict) and isinstance(parsed.get("problems"), list):
        return parsed["problems"]
    raise ValueError("Input JSON must be a list of problem objects or {'problems': [...]}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate & import CodeArena problem packs safely.")
    parser.add_argument("--input", required=True, help="Path to JSON or JSONL problem pack")
    parser.add_argument("--apply", action="store_true", help="Insert valid problems into MongoDB codearena_custom_problems")
    args = parser.parse_args()

    pack_path = Path(args.input)
    if not pack_path.exists():
        print(f"ERROR: File not found: {pack_path}")
        return 1

    records = load_pack(pack_path)
    seen_ids = {p["id"] for p in BUILTIN_CODEARENA_PROBLEMS}
    seen_slugs = {p["slug"] for p in BUILTIN_CODEARENA_PROBLEMS}
    seen_fps = {compute_problem_fingerprint(p["title"], p["problem_statement"]) for p in BUILTIN_CODEARENA_PROBLEMS}

    valid_docs: List[Dict[str, Any]] = []
    errors: List[str] = []

    for idx, raw in enumerate(records):
        try:
            prob = CodeArenaProblemSchema(**raw)
            fp = compute_problem_fingerprint(prob.title, prob.problem_statement)
            if prob.id in seen_ids or prob.slug in seen_slugs or fp in seen_fps:
                errors.append(f"Row {idx} ({prob.id}): Duplicate id/slug/content skipped.")
                continue
            doc = prob.model_dump()
            doc["content_fingerprint"] = fp
            seen_ids.add(prob.id)
            seen_slugs.add(prob.slug)
            seen_fps.add(fp)
            valid_docs.append(doc)
        except Exception as exc:
            errors.append(f"Row {idx}: Validation failed -> {exc}")

    print(f"Pack loaded: {len(records)} rows | Valid unique: {len(valid_docs)} | Rejected: {len(errors)}")
    for err in errors[:20]:
        print(f"  - {err}")

    if not args.apply:
        print("Dry-run complete (no database writes). Pass --apply to import valid records.")
        return 0 if not errors else 2

    if not valid_docs:
        print("Nothing new to import.")
        return 0

    settings = get_settings()
    db = MongoDBManager.get_database(settings)
    inserted = 0
    for doc in valid_docs:
        res = db.codearena_custom_problems.update_one(
            {"id": doc["id"]},
            {"$setOnInsert": doc},
            upsert=True,
        )
        if res.upserted_id is not None:
            inserted += 1
    print(f"Import complete: {inserted} new problem(s) inserted into codearena_custom_problems.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
