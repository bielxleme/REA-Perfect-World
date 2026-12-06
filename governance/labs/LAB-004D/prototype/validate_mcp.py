"""One non-invasive check that rea-lab tools are visible to non-interactive Codex."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "LAB-004B"), str(ROOT / "LAB-004C")]
from coordinator import Coordinator  # noqa: E402
from adapters import configure, discover, run_controlled  # noqa: E402

PROMPT = """LAB-004D MCP availability check. Do not invoke any tool, do not run commands, do not inspect files, and do not open a binary. Based only on the tool definitions visible in this non-interactive session, return compact JSON with: rea_lab_available (boolean), rea_lab_tool_names (array of every visible tool whose name starts mcp__rea_lab__), and reason. If no such tool definition is visible, rea_lab_available must be false."""

def agent_message(stream: str) -> dict:
    for line in reversed(stream.splitlines()):
        try:
            item = json.loads(line).get("item", {})
            if item.get("type") == "agent_message": return json.loads(item["text"])
        except (json.JSONDecodeError, KeyError, TypeError):
            pass
    return {"rea_lab_available": False, "rea_lab_tool_names": [], "reason": "No structured response"}

def main():
    folder = Path(__file__).parent; evidence = folder / "evidence"; evidence.mkdir(exist_ok=True)
    coord = Coordinator(folder / "state.sqlite3")
    try:
        probes = discover(); configure(coord, probes)
        result = run_controlled(coord, "codex", PROMPT, timeout=90, trust_project=True)
        visible = agent_message(result["stdout"])
        path = evidence / f"task-{result['task_id']}-mcp-visibility.json"
        path.write_text(json.dumps({"lab":"LAB-004D", "task_id":result["task_id"], "output_sha256":result["output_sha256"], "visibility":visible}, indent=2), encoding="utf-8")
        state = "COMPLETED" if visible.get("rea_lab_available") else "BLOCKED"
        coord.db.execute("UPDATE tasks SET state=?,updated_at=datetime('now') WHERE id=?", (state, result["task_id"]))
        coord.log(result["task_id"], "MCP_VISIBILITY", json.dumps(visible)); coord.log(result["task_id"], "EVIDENCE_WRITTEN", path.name); coord.db.commit()
        print(json.dumps({"evidence":path.name, "visibility":visible, **result}, indent=2))
    finally: coord.close()

if __name__ == "__main__": main()
