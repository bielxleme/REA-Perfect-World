from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path

from toolkit.core.foundation import CONTRACT_VERSION, SCHEMA_VERSION, TOOLKIT_VERSION, Config, ModuleManifest, demo, file_hash


def emit(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="rea-toolkit")
    commands = root.add_subparsers(dest="command", required=True)
    for name in ("version", "demo", "modules"):
        commands.add_parser(name)
    for name in ("environment", "config"):
        item = commands.add_parser(name); item.add_argument("--config", required=True)
    item = commands.add_parser("validate-manifest"); item.add_argument("path")
    item = commands.add_parser("integrity"); item.add_argument("path")
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        if args.command == "version": emit({"toolkit_version": TOOLKIT_VERSION, "contract_version": CONTRACT_VERSION, "schema_version": SCHEMA_VERSION})
        elif args.command == "demo": emit(demo())
        elif args.command == "modules": emit(demo()["modules"])
        elif args.command in {"environment", "config"}:
            config = Config.from_json(Path(args.config))
            if args.command == "environment": emit({"python": platform.python_version(), "profile": config.profile.__dict__, "workspace_root": str(config.workspace_root), "resource_enforcement": "DECLARED_ONLY_IN_TK_00"})
            else: emit({"workspace_root": str(config.workspace_root), "protected_source_roots": [str(x) for x in config.original_source_roots], "private_record_roots": [str(x) for x in config.private_record_roots]})
        elif args.command == "validate-manifest":
            raw = json.loads(Path(args.path).read_text(encoding="utf-8")); ModuleManifest(**raw).validate(); emit({"valid": True, "module_id": raw["module_id"]})
        else: emit({"path": args.path, "algorithm": "sha256", "hash": file_hash(Path(args.path))})
        return 0
    except (OSError, json.JSONDecodeError, ValueError) as error:
        emit({"valid": False, "error": str(error), "error_type": type(error).__name__})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
