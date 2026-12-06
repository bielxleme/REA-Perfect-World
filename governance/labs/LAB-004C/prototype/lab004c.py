from __future__ import annotations

import argparse
import json
from pathlib import Path

from adapters import Coordinator, configure, discover, run_controlled, validate_process_controls


def main() -> None:
    parser = argparse.ArgumentParser(description="LAB-004C real-executor adapter harness")
    parser.add_argument("--db", type=Path, default=Path(__file__).with_name("state.sqlite3"))
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--status", action="store_true", help="show persisted task states")
    parser.add_argument("--validate-process-controls", action="store_true")
    parser.add_argument("--run-codex", action="store_true", help="one controlled Codex task")
    parser.add_argument("--run-local", action="store_true", help="one controlled Ollama task")
    args = parser.parse_args()
    coordinator = Coordinator(args.db)
    try:
        probes = discover()
        configure(coordinator, probes)
        if args.discover:
            print(json.dumps({key: value.__dict__ for key, value in probes.items()}, indent=2))
        if args.status:
            rows = [dict(row) for row in coordinator.db.execute("SELECT id,title,state,active_executor,updated_at FROM tasks ORDER BY id")]
            print(json.dumps(rows, indent=2))
        if args.validate_process_controls:
            result = validate_process_controls()
            coordinator.log(None, "PROCESS_CONTROL_VALIDATED", json.dumps(result))
            coordinator.db.commit()
            print(json.dumps(result, indent=2))
        if args.run_codex:
            print(json.dumps(run_controlled(coordinator, "codex", "Reply with exactly: LAB-004C_OK", timeout=90), indent=2))
        if args.run_local:
            print(json.dumps(run_controlled(coordinator, "local", "Reply with exactly: LAB-004C_LOCAL_OK", timeout=90), indent=2))
        if not args.discover and not args.status and not args.validate_process_controls and not args.run_codex and not args.run_local:
            parser.error("choose --discover, --run-codex, or --run-local")
    finally:
        coordinator.close()


if __name__ == "__main__":
    main()
