"""LAB-004B: persistent, provider-free coordinator prototype.

This program never invokes an AI provider. Executors are labels recorded in SQLite.
It is intentionally small: safe handoff happens only after a checkpoint exists.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


EXECUTORS = ("claude", "codex", "gemini", "local")
ACTIVE = "RUNNING"


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Coordinator:
    def __init__(self, database: Path):
        self.database = Path(database)
        self.db = sqlite3.connect(self.database)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self._schema()
        self.recover_unclean_work()

    def close(self) -> None:
        self.db.close()

    def _schema(self) -> None:
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
              id INTEGER PRIMARY KEY, title TEXT NOT NULL, state TEXT NOT NULL,
              priority_json TEXT NOT NULL, active_executor TEXT,
              auto_resume INTEGER NOT NULL DEFAULT 0,
              cpu_limit REAL NOT NULL, memory_mb INTEGER NOT NULL, pids_limit INTEGER NOT NULL,
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS checkpoints (
              id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES tasks(id),
              label TEXT NOT NULL, evidence_sha256 TEXT NOT NULL, is_safe INTEGER NOT NULL,
              created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS executor_limits (
              executor TEXT PRIMARY KEY, available INTEGER NOT NULL,
              detail TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS activities (
              id INTEGER PRIMARY KEY, task_id INTEGER REFERENCES tasks(id), event TEXT NOT NULL,
              detail TEXT NOT NULL, at TEXT NOT NULL
            );
            """
        )
        for executor in EXECUTORS:
            self.db.execute(
                "INSERT OR IGNORE INTO executor_limits VALUES (?, 1, 'available', ?)",
                (executor, now()),
            )
        self.db.commit()

    def log(self, task_id: int | None, event: str, detail: str) -> None:
        self.db.execute("INSERT INTO activities(task_id,event,detail,at) VALUES(?,?,?,?)",
                        (task_id, event, detail, now()))

    def enqueue(self, title: str, priority=EXECUTORS, resources=(1.0, 512, 128), auto_resume=False) -> int:
        if tuple(priority) != tuple(x for x in priority if x in EXECUTORS) or not priority:
            raise ValueError("priority must contain known executor labels")
        cpu, memory, pids = resources
        stamp = now()
        cur = self.db.execute(
            """INSERT INTO tasks(title,state,priority_json,active_executor,auto_resume,cpu_limit,memory_mb,pids_limit,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (title, "PENDING", json.dumps(tuple(priority)), None, int(auto_resume), cpu, memory, pids, stamp, stamp),
        )
        task_id = int(cur.lastrowid)
        self.log(task_id, "ENQUEUED", f"resources=cpu:{cpu},memory_mb:{memory},pids:{pids}")
        self.db.commit()
        return task_id

    def _task(self, task_id: int) -> sqlite3.Row:
        row = self.db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not row:
            raise KeyError(task_id)
        return row

    def _available(self, executor: str) -> bool:
        row = self.db.execute("SELECT available FROM executor_limits WHERE executor=?", (executor,)).fetchone()
        return bool(row and row["available"])

    def _pick(self, priority) -> str | None:
        return next((name for name in priority if self._available(name)), None)

    def set_executor_limit(self, executor: str, available: bool, detail: str) -> None:
        if executor not in EXECUTORS:
            raise ValueError(executor)
        self.db.execute("UPDATE executor_limits SET available=?, detail=?, updated_at=? WHERE executor=?",
                        (int(available), detail, now(), executor))
        self.log(None, "EXECUTOR_AVAILABLE" if available else "EXECUTOR_LIMITED", f"{executor}: {detail}")
        self.db.commit()

    def start(self, task_id: int) -> str:
        task = self._task(task_id)
        if task["state"] in {"STOPPED", "COMPLETED"}:
            raise RuntimeError(f"manual release required from {task['state']}")
        selected = self._pick(json.loads(task["priority_json"]))
        if not selected:
            self.db.execute("UPDATE tasks SET state='WAITING_LIMIT',updated_at=? WHERE id=?", (now(), task_id))
            self.log(task_id, "WAITING_LIMIT", "no authorized simulated executor available")
            self.db.commit()
            return "WAITING_LIMIT"
        self.db.execute("UPDATE tasks SET state=?,active_executor=?,updated_at=? WHERE id=?",
                        (ACTIVE, selected, now(), task_id))
        self.log(task_id, "STARTED", f"executor={selected}; simulated; no provider call")
        self.db.commit()
        return selected

    def checkpoint(self, task_id: int, label: str, evidence_sha256: str, safe=True) -> None:
        task = self._task(task_id)
        self.db.execute("INSERT INTO checkpoints(task_id,label,evidence_sha256,is_safe,created_at) VALUES(?,?,?,?,?)",
                        (task_id, label, evidence_sha256, int(safe), now()))
        self.log(task_id, "CHECKPOINT", f"{label}; safe={safe}; sha256={evidence_sha256}")
        self.db.commit()
        if task["state"] == ACTIVE and safe:
            self.return_to_priority(task_id)

    def _has_safe_checkpoint(self, task_id: int) -> bool:
        return bool(self.db.execute("SELECT 1 FROM checkpoints WHERE task_id=? AND is_safe=1 ORDER BY id DESC LIMIT 1", (task_id,)).fetchone())

    def switch_on_limit(self, task_id: int, detail: str) -> str:
        task = self._task(task_id)
        if task["state"] != ACTIVE or not task["active_executor"]:
            raise RuntimeError("only a running task can switch")
        self.set_executor_limit(task["active_executor"], False, detail)
        if not self._has_safe_checkpoint(task_id):
            raise RuntimeError("handoff denied: safe checkpoint required")
        candidate = self._pick(json.loads(task["priority_json"]))
        if not candidate:
            self.db.execute("UPDATE tasks SET state='WAITING_LIMIT',active_executor=NULL,updated_at=? WHERE id=?", (now(), task_id))
            self.log(task_id, "WAITING_LIMIT", "all simulated executors unavailable")
            self.db.commit()
            return "WAITING_LIMIT"
        self.db.execute("UPDATE tasks SET active_executor=?,updated_at=? WHERE id=?", (candidate, now(), task_id))
        self.log(task_id, "HANDOFF", f"executor={candidate}; reason={detail}")
        self.db.commit()
        return candidate

    def return_to_priority(self, task_id: int) -> bool:
        task = self._task(task_id)
        priority = json.loads(task["priority_json"])
        primary = priority[0]
        if task["state"] == ACTIVE and task["active_executor"] != primary and self._available(primary):
            self.db.execute("UPDATE tasks SET active_executor=?,updated_at=? WHERE id=?", (primary, now(), task_id))
            self.log(task_id, "RETURN_PRIORITY", f"executor={primary}; safe checkpoint")
            self.db.commit()
            return True
        return False

    def pause(self, task_id: int) -> None:
        self._task(task_id)
        self.db.execute("UPDATE tasks SET state='PAUSED',updated_at=? WHERE id=?", (now(), task_id))
        self.log(task_id, "PAUSED", "persistent; explicit resume required")
        self.db.commit()

    def stop(self, task_id: int) -> None:
        self._task(task_id)
        self.db.execute("UPDATE tasks SET state='STOPPED',active_executor=NULL,updated_at=? WHERE id=?", (now(), task_id))
        self.log(task_id, "STOPPED", "persistent; automatic restart forbidden")
        self.db.commit()

    def recover_unclean_work(self) -> None:
        rows = self.db.execute("SELECT id FROM tasks WHERE state=?", (ACTIVE,)).fetchall()
        for row in rows:
            self.db.execute("UPDATE tasks SET state='PAUSED',updated_at=? WHERE id=?", (now(), row["id"]))
            self.log(row["id"], "RECOVERED", "unclean exit; retained checkpoint; explicit resume required")
        if rows:
            self.db.commit()

    def renew_and_resume(self) -> list[int]:
        resumed = []
        for task in self.db.execute("SELECT id FROM tasks WHERE state='WAITING_LIMIT' AND auto_resume=1").fetchall():
            if self._has_safe_checkpoint(task["id"]) and self.start(task["id"]) != "WAITING_LIMIT":
                resumed.append(task["id"])
        return resumed

    def task(self, task_id: int) -> dict:
        return dict(self._task(task_id))


def run_self_test() -> None:
    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder) / "state.sqlite3"
        c = Coordinator(db)
        task = c.enqueue("simulated handoff", auto_resume=True, resources=(0.5, 256, 64))
        assert c.start(task) == "claude"
        c.checkpoint(task, "cp-1", "a" * 64)
        assert c.switch_on_limit(task, "simulated quota reached") == "codex"
        c.set_executor_limit("claude", True, "simulated renewal")
        c.checkpoint(task, "cp-2", "b" * 64)
        assert c.task(task)["active_executor"] == "claude"
        c.pause(task)
        c.close()
        c = Coordinator(db)
        assert c.task(task)["state"] == "PAUSED"
        c.start(task)
        c.close()  # next open simulates a process that terminated without cleanup
        c = Coordinator(db)
        assert c.task(task)["state"] == "PAUSED"
        c.stop(task)
        c.close()
        c = Coordinator(db)
        assert c.task(task)["state"] == "STOPPED"
        try:
            c.start(task)
            raise AssertionError("stopped task restarted")
        except RuntimeError:
            pass
        waiting = c.enqueue("renewal", auto_resume=True)
        c.set_executor_limit("claude", False, "test")
        c.set_executor_limit("codex", False, "test")
        c.set_executor_limit("gemini", False, "test")
        c.set_executor_limit("local", False, "test")
        assert c.start(waiting) == "WAITING_LIMIT"
        c.checkpoint(waiting, "cp-wait", "c" * 64)
        c.set_executor_limit("local", True, "simulated renewal")
        assert c.renew_and_resume() == [waiting]
        assert c.task(waiting)["active_executor"] == "local"
        assert c.task(waiting)["memory_mb"] == 512
        c.close()
    print("LAB-004B self-test: PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        run_self_test()
    else:
        parser.error("Use --self-test; this prototype exposes no provider integrations.")
