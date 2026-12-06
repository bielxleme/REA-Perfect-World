"""One bounded coordinator -> Codex -> REA MCP -> evidence run."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "LAB-004B"), str(ROOT / "LAB-004C")]
from coordinator import Coordinator  # noqa: E402
from adapters import configure, discover, run_controlled  # noqa: E402

PROMPT = """LAB-004D isolated validation. Use only the configured REA MCP tools and only the permitted test fixture D:\\REA-Lab\\fixtures\\mathfix.exe. Do not inspect any other file. Open the fixture, inspect the small function at address 0x401000 (not gcd), obtain its name/signature and a one-sentence behavioral summary, then close the binary. Do not change annotations or write files. Return compact JSON only with keys address, function_name, signature, summary, rea_mcp_used, closed. Do not delegate or call any other tool."""

def agent_result(stream: str) -> dict:
    """Extract only the final structured agent message from Codex JSONL output."""
    for line in reversed(stream.splitlines()):
        try:
            item = json.loads(line).get("item", {})
            if item.get("type") == "agent_message":
                return json.loads(item["text"])
        except (json.JSONDecodeError, KeyError, TypeError):
            continue
    return {"rea_mcp_used": False, "closed": False, "summary": "No structured agent result"}

def main():
    folder = Path(__file__).parent; evidence = folder / "evidence"; evidence.mkdir(exist_ok=True)
    coord = Coordinator(folder / "state.sqlite3")
    try:
        probes = discover(); configure(coord, probes)
        if not probes["codex"].runnable:
            raise RuntimeError("Codex is not authorized/runnable")
        result = run_controlled(coord, "codex", PROMPT, timeout=120, trust_project=True)
        rea = agent_result(result["stdout"])
        item = {"lab": "LAB-004D", "source": "Codex -> REA MCP", "task_id": result["task_id"],
                "executor": result["executor"], "output_sha256": result["output_sha256"],
                "resource_limits_applied": result["resource_limits_applied"], "rea_result": rea}
        path = evidence / f"task-{result['task_id']}-codex-rea.json"
        path.write_text(json.dumps(item, indent=2, ensure_ascii=False), encoding="utf-8")
        if not (rea.get("rea_mcp_used") and rea.get("closed")):
            coord.db.execute("UPDATE tasks SET state='BLOCKED',updated_at=datetime('now') WHERE id=?", (result["task_id"],))
            coord.log(result["task_id"], "PIPELINE_BLOCKED", rea.get("summary", "REA MCP not confirmed"))
        coord.log(result["task_id"], "EVIDENCE_WRITTEN", str(path.name)); coord.db.commit()
        print(json.dumps({"evidence": path.name, "rea_result": rea, **result}, ensure_ascii=False, indent=2))
    finally: coord.close()

if __name__ == "__main__": main()
