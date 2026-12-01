"""Run the same five randomized arms on all 164 FC-RewardBench tool pairs."""
import contextlib
import sqlite3
import fcntl
from ablation import prepare
from judge_study import ROOT,run
if __name__=='__main__':
    with (ROOT/'.study.lock').open('a') as lock,contextlib.closing(sqlite3.connect(ROOT/'study.sqlite3',timeout=20)) as db:
        fcntl.flock(lock,fcntl.LOCK_EX)
        prepare(db,'repeat','fc_ablation')
        run(db,'fc_ablation',workers=40)
