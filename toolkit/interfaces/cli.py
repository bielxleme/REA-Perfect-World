from __future__ import annotations

import argparse
import json
import os
import platform
import tempfile
import uuid
from pathlib import Path

from toolkit.batch.processor import BatchError, BatchProcessor, BatchTask, StopRequired, sanitize_diagnostic
from toolkit.core.foundation import CONTRACT_VERSION, SCHEMA_VERSION, TOOLKIT_VERSION, PROFILES, Config, ModuleManifest, canonical, demo, file_hash, load_json
from toolkit.validation.resource_validator import CATEGORY_POLICIES, ResourceValidator, default_registry
from toolkit.conversion.data_converter import SUPPORTED, DataConverter, default_registry as converter_registry


def emit(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="rea-toolkit")
    commands = root.add_subparsers(dest="command", required=True)
    for name in ("version", "demo", "modules"):
        commands.add_parser(name)
    for name in ("environment", "config"):
        item = commands.add_parser(name); item.add_argument("--config", required=True)
    item = commands.add_parser("validate-manifest"); item.add_argument("path")
    item = commands.add_parser("integrity"); item.add_argument("path")
    for name in ("batch-status", "batch-run", "batch-stop", "batch-cache", "batch-profiles", "batch-recover", "batch-unlock"):
        item = commands.add_parser(name); item.add_argument("--config", required=True)
        if name == "batch-run": item.add_argument("--until-idle", action="store_true")
    item = commands.add_parser("batch-submit"); item.add_argument("--config", required=True); item.add_argument("--id", required=True); item.add_argument("--source-hash", required=True); item.add_argument("--configuration-hash", required=True); item.add_argument("--depends-on", default=""); item.add_argument("--priority", type=int, default=0); item.add_argument("--write-key"); item.add_argument("--operation", default="identity"); item.add_argument("--payload", default="{}")
    for name in ("batch-pause", "batch-cancel", "batch-checkpoints"):
        item = commands.add_parser(name); item.add_argument("--config", required=True); item.add_argument("--id", required=True)
    item = commands.add_parser("batch-resume"); item.add_argument("--config", required=True); item.add_argument("--id")
    item = commands.add_parser("batch-set-profile"); item.add_argument("--config", required=True); item.add_argument("--profile", choices=("economic", "balanced", "intensive"), required=True)
    commands.add_parser("batch-demo")
    commands.add_parser("validators")
    commands.add_parser("validation-levels")
    item = commands.add_parser("validation-policy"); item.add_argument("--category", choices=tuple(CATEGORY_POLICIES), required=True)
    for name in ("validate-synthetic", "validation-report", "validation-evidence", "validation-divergences", "validation-eligibility"):
        item = commands.add_parser(name); item.add_argument("--category", choices=tuple(CATEGORY_POLICIES), required=True); item.add_argument("--fixture", required=True)
    item = commands.add_parser("validation-demo")
    commands.add_parser("converters")
    commands.add_parser("conversion-categories")
    item = commands.add_parser("convert-synthetic"); item.add_argument("--fixture", required=True)
    commands.add_parser("conversion-demo")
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
            raw = load_json(Path(args.path).read_text(encoding="utf-8")); ModuleManifest(**raw).validate(); emit({"valid": True, "module_id": raw["module_id"]})
        elif args.command == "validators":
            emit({"validators": [item.as_dict() for item in default_registry().list()]})
        elif args.command == "validation-levels":
            emit({"levels": [{"id": f"V{number:02d}", "name": name} for number, name in enumerate(("integrity", "structural", "referential", "semantic", "mathematical", "functional", "visual", "dynamic", "comparative", "regression"), 1)]})
        elif args.command == "validation-policy":
            emit(CATEGORY_POLICIES[args.category].as_dict())
        elif args.command in {"validate-synthetic", "validation-report", "validation-evidence", "validation-divergences", "validation-eligibility"}:
            resource = load_json(Path(args.fixture).read_text(encoding="utf-8")); report = ResourceValidator().validate(resource, CATEGORY_POLICIES[args.category], required_fields=tuple(resource.get("required_fields", ())))
            if args.command == "validation-evidence": emit({"resource_hash": report["resource_hash"], "evidence": [value for result in report["results"] for value in result["evidence"]]})
            elif args.command == "validation-divergences": emit({"resource_hash": report["resource_hash"], "divergences": [value for result in report["results"] for value in result["divergences"]]})
            elif args.command == "validation-eligibility": emit(report["promotion"])
            else: emit(report)
        elif args.command == "validation-demo":
            content = {"id": "synthetic:demo", "amount": 7}
            resource = {"source_scope": "synthetic", "content": content, "sha256": __import__("hashlib").sha256(json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest(), "size": len(json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")), "evidence_class": "EXPERIMENTAL"}
            emit(ResourceValidator().validate(resource, CATEGORY_POLICIES["formulas"], required_fields=("id", "amount"), mathematics={"actual": 7, "expected": 7, "tolerance": 0}))
        elif args.command == "converters":
            emit({"converters": [item.as_dict() for item in converter_registry().list()]})
        elif args.command == "conversion-categories":
            emit({"categories": SUPPORTED})
        elif args.command == "convert-synthetic":
            raw = load_json(Path(args.fixture).read_text(encoding="utf-8")); result = DataConverter().convert(raw, source_hash=__import__("hashlib").sha256(Path(args.fixture).read_bytes()).hexdigest()); emit({"conversion": result, "validation": DataConverter.validation_report(result)})
        elif args.command == "conversion-demo":
            source = {"source_scope": "synthetic", "format": "json-ir", "category": "experience_progression", "classification": "EXPERIMENTAL", "records": [{"original_id": "level:1", "index": 1, "known": {"experience": 100}, "unknown": {"opaque": "preserved"}}]}
            result = DataConverter().convert(source, source_hash=__import__("hashlib").sha256(canonical(source)).hexdigest()); emit({"conversion": result, "validation": DataConverter.validation_report(result)})
        elif args.command.startswith("batch-"):
            if args.command == "batch-demo":
                with tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    processor = BatchProcessor(Config.from_mapping({"workspace_root": str(root / "workspace"), "original_source_roots": [str(root / "sources")], "private_record_roots": [str(root / "records")], "allow_workspace_creation": True}))
                    processor.submit(BatchTask("demo-first", source_hash="a" * 64, configuration_hash="b" * 64, payload={"synthetic": True}))
                    first = processor.run_until_idle(); processor.submit(BatchTask("demo-repeat", source_hash="a" * 64, configuration_hash="b" * 64, payload={"synthetic": True}))
                    second = processor.run_until_idle(); emit({"synthetic_only": True, "first": first, "second": second})
            else:
                if args.command == "batch-set-profile":
                    config_path = Path(args.config)
                    if config_path.is_symlink() or not config_path.is_absolute(): raise ValueError("profile configuration must be an absolute regular file")
                    raw = load_json(config_path.read_text(encoding="utf-8")); raw["resource_profile"] = args.profile
                    temporary = config_path.with_name(f".{config_path.name}.{uuid.uuid4().hex}.tmp")
                    with temporary.open("w", encoding="utf-8", newline="\n") as stream: json.dump(raw, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False); stream.flush(); os.fsync(stream.fileno())
                    os.replace(temporary, config_path); emit({"profile": args.profile, "updated": True}); return 0
                processor = BatchProcessor(Config.from_json(Path(args.config)))
                if args.command == "batch-submit":
                    dependencies = tuple(item for item in args.depends_on.split(",") if item)
                    processor.submit(BatchTask(args.id, source_hash=args.source_hash, configuration_hash=args.configuration_hash, dependencies=dependencies, priority=args.priority, write_key=args.write_key or args.id, operation=args.operation, payload=load_json(args.payload))); emit({"submitted": args.id})
                elif args.command == "batch-status": emit({"stopped": processor.store.stopped(), "tasks": [{"task_id": row["task_id"], "status": row["status"], "priority": row["priority"], "error": row["error"]} for row in processor.store.list()]})
                elif args.command == "batch-run": emit({"tasks": processor.run_until_idle() if args.until_idle else processor.run_ready()})
                elif args.command == "batch-stop": processor.stop(); emit({"stopped": True})
                elif args.command == "batch-resume": processor.resume(args.id); emit({"resumed": args.id or "scheduler"})
                elif args.command == "batch-pause": processor.pause(args.id); emit({"paused": args.id})
                elif args.command == "batch-cancel": processor.cancel(args.id); emit({"cancelled": args.id})
                elif args.command == "batch-cache":
                    with processor.store.connect() as db: emit({"entries": [dict(row) for row in db.execute("SELECT cache_key,output_path,output_hash,valid FROM cache_entries ORDER BY cache_key")]})
                elif args.command == "batch-checkpoints":
                    with processor.store.connect() as db: emit({"checkpoints": [dict(row) for row in db.execute("SELECT sequence,checkpoint_hash,checkpoint_json FROM checkpoints WHERE task_id=? ORDER BY sequence", (args.id,))]})
                elif args.command == "batch-profiles": emit({"profiles": {name: profile.__dict__ for name, profile in PROFILES.items()}, "active": processor.config.profile.name, "enforcement": "NATIVE_WINDOWS_JOB_OBJECT_REQUIRED"})
                elif args.command == "batch-recover": emit({"recovered": [row["task_id"] for row in processor.store.list() if row["status"] == "PARTIAL"], "auto_restart": False})
                elif args.command == "batch-unlock": processor.unlock_stale_execution(); emit({"unlocked": True, "explicit": True})
        else: emit({"path": args.path, "algorithm": "sha256", "hash": file_hash(Path(args.path))})
        return 0
    except (BatchError, OSError, json.JSONDecodeError, ValueError) as error:
        emit({"valid": False, "error": sanitize_diagnostic(str(error)), "error_type": type(error).__name__})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
