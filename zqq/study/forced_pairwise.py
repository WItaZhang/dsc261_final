"""Rejudge every saved FC-RewardBench pairwise request with a binary winner."""
import argparse
import contextlib
import fcntl
import json
import random
import sqlite3
from judge_study import MODEL, ROOT, encode, run

PHASE = "forced_fc"
BUDGET = 3.75
OLD = ("Choose the better call first (TIE if equally good), then rate each. "
       "Return only JSON with winner (A, B or TIE), score_A, score_B.")
NEW = ("Choose exactly one better call first, then rate each. "
       "Return only JSON with winner (A or B), score_A, score_B.")
EXPECTED = {"original": 1968, "night": 1656, "scale100": 1000, "fc_ablation": 1640}


def score_limit(name):
    return 100 if name.startswith("forced/scale100/") else 5


def prepare(db):
    originals = db.execute("""select id, phase, body, state from jobs
        where (phase in ('pilot','main','extra','scale100','fc_ablation')
            or id like 'night/repeat/%' or id like 'night/holdout/%')
          and (id like '%/pair-good-first' or id like '%/pair-bad-first')
        order by id""")
    waves = {wave: [] for wave in EXPECTED}
    for name, phase, body, state in originals:
        payload = json.loads(body)
        if state != "done" or payload["model"] != MODEL:
            raise ValueError(f"Unexpected source state or model: {name}")
        prompt = payload["messages"][0]["content"]
        if not prompt.startswith(OLD + "\n") or prompt.count(OLD) != 1:
            raise ValueError(f"Unexpected source prompt: {name}")
        forced_name = "forced/" + name
        new_prompt = NEW + prompt[len(OLD):]
        if "TIE" in new_prompt or f"0 to {score_limit(forced_name)}" not in new_prompt:
            raise ValueError(f"Unexpected winner instruction or rubric: {name}")
        payload["messages"][0]["content"] = new_prompt
        wave = "original" if phase in ("pilot", "main", "extra") else phase
        waves[wave].append((forced_name, PHASE, encode(payload)))
    if {wave: len(jobs) for wave, jobs in waves.items()} != EXPECTED:
        raise ValueError("The FC-RewardBench source manifest is incomplete.")
    rng = random.Random(2611122)
    jobs = []
    for wave in waves.values():
        rng.shuffle(wave)
        jobs.extend(wave)
    saved = db.execute("select id, phase, body from jobs where phase=? order by id", (PHASE,)).fetchall()
    if saved:
        if saved != sorted(jobs):
            raise ValueError("The saved forced-choice manifest differs from the current inputs.")
    else:
        with db:
            db.executemany("insert into jobs(id,phase,body) values(?,?,?)", jobs)


def status(db):
    states = dict(db.execute("select state, count(*) from jobs where phase=? group by state", (PHASE,)))
    cost, reserved = db.execute("""select coalesce(sum(a.cost),0), coalesce(sum(coalesce(a.cost,a.reserve)),0)
        from attempts a join jobs j on j.id=a.job where j.phase=?""", (PHASE,)).fetchone()
    print(f"{states.get('done',0):,}/{sum(EXPECTED.values()):,} complete. "
          f"Recorded ${cost:.4f}, including reservations ${reserved:.4f}.", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("prepare", "run", "status"))
    p.add_argument("--workers", type=int, default=32)
    args = p.parse_args()
    if args.workers < 1:
        p.error("Use at least one worker.")
    with contextlib.closing(sqlite3.connect(ROOT/"study.sqlite3", timeout=20)) as db:
        if args.action == "status":
            status(db)
            return
        with (ROOT/".study.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            prepare(db)
            if args.action == "run":
                run(db, PHASE, workers=args.workers, allow_ties=False,
                    score_limit_for_job=score_limit, phase_budget=BUDGET)
            status(db)


if __name__ == "__main__":
    main()
