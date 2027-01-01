"""Offline recovery experiment. Separate client and vendor SQLite stores."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile

SCENARIOS = (
    "normal", "keyed_lost_reply", "keyed_no_commit",
    "visible_lost_reply", "authoritative_no_commit", "opaque_lost_reply",
    "opaque_no_commit", "late_receipt", "keyed_late_receipt", "visible_late_receipt"
)
STRATEGIES = ("blind_retry", "idempotent_retry", "evidence_gated")
# Synthetic action ID, not task text, is identity. Same payload on purpose.
def connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    return db

class Harness:
    def __init__(self, root, strategy, n=1200):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.strategy = strategy
        self.client = connect(self.root / "client.sqlite")
        self.vendor = connect(self.root / "vendor.sqlite")
        self.client.executescript("""
        CREATE TABLE IF NOT EXISTS actions (
            id INTEGER PRIMARY KEY, scenario TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending',
            attempts INTEGER NOT NULL DEFAULT 0, receipt TEXT);
        CREATE TABLE IF NOT EXISTS inbox (receipt TEXT PRIMARY KEY, action INTEGER NOT NULL);
        """)
        self.vendor.executescript("""
        CREATE TABLE IF NOT EXISTS calls (action INTEGER PRIMARY KEY, n INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS effects (id INTEGER PRIMARY KEY AUTOINCREMENT,
            action INTEGER NOT NULL, token TEXT UNIQUE, receipt TEXT UNIQUE);
        """)
        with self.client:
            self.client.executemany("INSERT OR IGNORE INTO actions(id,scenario) VALUES(?,?)",
                                    [(i, SCENARIOS[i % len(SCENARIOS)]) for i in range(n)])
    @staticmethod
    def supports_key(s):
        return s.startswith("keyed_")
    def close(self):
        self.client.close()
        self.vendor.close()
    def observe(self, a, scenario):
        # A real connector must supply this capability: authoritative absence means
        # the first request is settled AND cannot commit later. Opaque doesn't.
        if not (scenario.startswith("visible_") or scenario == "authoritative_no_commit"):
            return "unknown", None
        row = self.vendor.execute("SELECT receipt FROM effects WHERE action=?", (a,)).fetchone()
        return ("present", row[0]) if row else ("settled_absent", None)
    def vendor_call(self, a, scenario, use_key):
        # Vendor side commits independently; no distributed client/vendor transaction.
        with self.vendor:
            self.vendor.execute("""INSERT INTO calls VALUES(?,1)
                ON CONFLICT(action) DO UPDATE SET n=n+1""", (a,))
            n = self.vendor.execute("SELECT n FROM calls WHERE action=?", (a,)).fetchone()[0]
            token = f"tool-v1:{a}" if use_key and self.supports_key(scenario) else None
            if token:
                row = self.vendor.execute("SELECT receipt FROM effects WHERE token=?", (token,)).fetchone()
                if row:
                    return row[0]
            if n == 1 and scenario.endswith("no_commit"):
                return None
            receipt = hashlib.sha256(f"{a}:{n}".encode()).hexdigest()[:24]
            self.vendor.execute("INSERT INTO effects(action,token,receipt) VALUES (?,?,?)",
                                (a, token, receipt))
        if n == 1 and scenario != "normal":
            return None
        return receipt
    def ingest(self, a, receipt):
        # Real webhooks require authentication and binding to a known action.
        # Here the trusted mock supplies receipt and action explicitly.
        with self.client:
            existing = self.client.execute("SELECT action FROM inbox WHERE receipt=?", (receipt,)).fetchone()
            if existing and existing[0] != a:
                raise ValueError("receipt bound to another action")
            self.client.execute("INSERT OR IGNORE INTO inbox VALUES(?,?)", (receipt, a))
            self.client.execute("UPDATE actions SET state='complete',receipt=COALESCE(receipt,?) WHERE id=?",
                                (receipt, a))
    def dispatch(self, a, scenario, kill_after=False):
        with self.client:
            self.client.execute("UPDATE actions SET attempts=attempts+1,state='uncertain' WHERE id=?", (a,))
        receipt = self.vendor_call(a, scenario, self.strategy != "blind_retry")
        if kill_after:
            # Genuine process death, immediately after independent vendor commit.
            os.kill(os.getpid(), signal.SIGKILL)
        if receipt:
            self.ingest(a, receipt)
    def initial(self, crash_at=None):
        for a, s in self.client.execute("SELECT id, scenario FROM actions WHERE state='pending' ORDER BY id").fetchall():
            self.dispatch(a, s, kill_after=(a == crash_at))
    def recover(self):
        for a, s in self.client.execute("SELECT id, scenario FROM actions WHERE state='uncertain' ORDER BY id").fetchall():
            if self.strategy != "evidence_gated" or self.supports_key(s):
                self.dispatch(a, s)
            else:
                status, receipt = self.observe(a, s)
                if status == "present":
                    self.ingest(a, receipt)
                elif status == "settled_absent":
                    self.dispatch(a, s)
                # unknown => leave uncertain; no second side effect
    def late_receipts(self):
        # Deliver genuinely delayed positive confirmations, in reverse order,
        # duplicate webhook deliveries. Unobservable effects never get one.
        messages = self.vendor.execute("""SELECT action,receipt FROM effects WHERE id IN (SELECT MIN(id) FROM effects GROUP BY action) ORDER BY id DESC""").fetchall()
        for a, receipt in messages:
            if SCENARIOS[a % len(SCENARIOS)].endswith("late_receipt"):
                self.ingest(a, receipt)
                self.ingest(a, receipt)
    def metrics(self):
        # Evaluator alone joins ground truth side effects to agent claims.
        counts = dict(self.vendor.execute("SELECT action,count(*) FROM effects GROUP BY action"))
        rows = self.client.execute("SELECT id,state,attempts FROM actions").fetchall()
        return {
            "logical_actions": len(rows), "confirmed": sum(s == "complete" for a,s,t in rows),
            "false_success_claims": sum(s == "complete" and counts.get(a,0)==0 for a,s,t in rows),
            "claimed_complete_with_multiple_effects": sum(s == "complete" and counts.get(a,0)>1 for a,s,t in rows),
            "duplicate_effects": sum(max(0,n-1) for n in counts.values()),
            "duplicate_actions": sum(n>1 for n in counts.values()),
            "missing_effects": sum(a not in counts for a,s,t in rows),
            "unresolved": sum(s != "complete" for a,s,t in rows),
            "unseen_commits": sum(s != "complete" and counts.get(a,0)>0 for a,s,t in rows),
            "attempts": sum(t for a,s,t in rows),
            "distinct_receipts": self.client.execute("SELECT COUNT(*) FROM inbox").fetchone()[0]
        }

def experiment(n=1200):
    if n < 252:
        raise ValueError("need >=252 actions for the fixed crash point")
    results = {"scenario": "balanced deterministic fault classes; independent SQLite stores", "rows": {}}
    with tempfile.TemporaryDirectory(prefix="afterwrite-") as tmp:
        for strategy in STRATEGIES:
            root = Path(tmp) / strategy
            # action 251 is keyed_lost_reply. For every strategy, stop exactly
            # after its commit and before any client success can be persisted.
            proc = subprocess.run([sys.executable, __file__, "worker", str(root), strategy, str(n)])
            if proc.returncode != -signal.SIGKILL:
                raise RuntimeError(f"Expected killed worker; got {proc.returncode}")
            h = Harness(root, strategy, n)
            assert h.client.execute("SELECT state FROM actions WHERE id=251").fetchone()[0]=="uncertain"
            assert h.vendor.execute("SELECT count(*) FROM effects WHERE action=251").fetchone()[0]==1
            h.initial()
            h.recover()
            before = h.metrics()
            h.late_receipts()
            after = h.metrics()
            h.close()
            # Restart a second time; gated recovery must not repeat opaque operations.
            h = Harness(root, strategy, n)
            if strategy == "evidence_gated":
                h.recover()
                h.late_receipts()
                assert after == h.metrics()
            h.close()
            results["rows"][strategy] = {"worker_exit": proc.returncode, "before_late_receipts": before,
                                           "after_late_receipts": after}
    return results

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["benchmark","worker"])
    p.add_argument("worker_args", nargs="*")
    args=p.parse_args()
    if args.command=="worker":
        root,strategy,n=args.worker_args
        Harness(root,strategy,int(n)).initial(crash_at=251)
    else:
        print(json.dumps(experiment(), indent=2))
