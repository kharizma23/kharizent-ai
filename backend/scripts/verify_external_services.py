r"""
Verify MongoDB Atlas connectivity, index initialization, and Gemini API connectivity
independently without printing any credentials.
Run from backend/: .\.venv\Scripts\python.exe scripts\verify_external_services.py
"""

import sys
from pathlib import Path

from pymongo.errors import OperationFailure, PyMongoError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai.gemini_client import GeminiProvider
from app.core.config import get_settings
from app.database.mongodb import MongoDBManager


def main() -> int:
    settings = get_settings()
    all_ok = True

    # 1. MongoDB Connectivity (ping only)
    db_connected = False
    mode = settings.resolved_database_mode
    if not settings.resolved_mongodb_uri:
        print(f"[MongoDB] mode={mode} status=not_configured configured=False connected=False")
        all_ok = False
    else:
        try:
            client = MongoDBManager.get_client(settings)
            client.admin.command("ping")
            db_connected = True
            mode_label = "Local MongoDB" if mode == "local" else "MongoDB Atlas"
            print(
                f"[MongoDB] mode={mode} status=connected configured=True connected=True "
                f"db={settings.mongodb_db_name} msg={mode_label} connection verified via ping."
            )
        except PyMongoError as exc:
            all_ok = False
            print(
                f"[MongoDB] mode={mode} status=unreachable configured=True connected=False "
                f"db={settings.mongodb_db_name} msg={exc.__class__.__name__}"
            )

    # 2. MongoDB Index Initialization (reported independently)
    if db_connected:
        try:
            outcomes = MongoDBManager.ensure_indexes(settings)
            changed = {k: v for k, v in outcomes.items() if v != "unchanged"}
            print(
                f"[MongoDB Indexes] status=ensured total={len(outcomes)} "
                f"changes={changed if changed else 'none (idempotent)'}"
            )
        except OperationFailure as exc:
            all_ok = False
            print(
                f"[MongoDB Indexes] status=schema_conflict code={exc.code} "
                f"error={exc.__class__.__name__}: {exc.details.get('errmsg', 'index error') if exc.details else str(exc)}"
            )
        except PyMongoError as exc:
            all_ok = False
            print(f"[MongoDB Indexes] status=error error={exc.__class__.__name__}")
        finally:
            MongoDBManager.close_client()
    else:
        print("[MongoDB Indexes] status=skipped reason=database_not_connected")

    # 3. Gemini API Connectivity (always runs independently of MongoDB/indexes)
    gemini_status = GeminiProvider(settings).verify_connectivity()
    if not gemini_status["connected"]:
        all_ok = False
    print(
        f"[Gemini] configured={gemini_status['configured']} "
        f"connected={gemini_status['connected']} model={gemini_status['model']} "
        f"msg={gemini_status['message']}"
    )

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
