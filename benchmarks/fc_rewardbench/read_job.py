"""Print one saved evaluator request and each recorded attempt as readable JSON."""
import argparse
import json
import sqlite3
from contextlib import closing
from restore_database import temporary_database


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job_id", help="Copy a job_id or second_job_id from a decision CSV")
    args = parser.parse_args()
    with temporary_database() as database, closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT phase, state, body FROM jobs WHERE id=?", (args.job_id,)).fetchone()
        if row is None:
            parser.error(f"Unknown job ID: {args.job_id}")
        phase, state, body = row
        req = json.loads(body)
        # The saved user content is itself a JSON string. Decode it for display.
        for message in req["messages"]:
            if message["role"] == "user":
                message["content"] = json.loads(message["content"])
        attempts = []
        for attempt, raw, error, cost in db.execute("""
                SELECT id,response,error,cost FROM attempts WHERE job=? ORDER BY id
                """, (args.job_id,)):
            attempts.append(dict(attempt_id=attempt, error=error, recorded_usd=cost,
                                 saved_response=json.loads(raw) if raw is not None else None))
    print(json.dumps(dict(job_id=args.job_id, phase=phase, state=state,
                          saved_request=req, attempts=attempts), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
