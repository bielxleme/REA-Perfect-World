from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

TOOLKIT_VERSION = "0.1.0"
CONTRACT_VERSION = "0.1"
SCHEMA_VERSION = "0.1"
OPERATING = frozenset({"PENDING", "RUNNING", "PAUSED", "COMPLETED", "PARTIAL", "FAILED", "BLOCKED", "CANCELLED", "SKIPPED", "CACHED"})
EVIDENCE = frozenset({"PROVEN", "PARTIAL", "HYPOTHESIS", "UNVERIFIED", "BLOCKED", "EXPERIMENTAL"})
FIDELITY = frozenset({"EXACT", "WITHIN_TOLERANCE", "PARTIAL", "DIVERGENT", "UNKNOWN", "NOT_TESTED"})
WORKSPACE_AREAS = ("intermediate", "converted", "cache", "checkpoints", "logs", "temporary", "validation")
TRANSITIONS = {"PENDING": {"RUNNING", "BLOCKED", "SKIPPED", "CANCELLED"}, "RUNNING": {"PAUSED", "COMPLETED", "PARTIAL", "FAILED", "BLOCKED", "CANCELLED", "CACHED"}, "PAUSED": {"RUNNING", "CANCELLED", "BLOCKED"}, "PARTIAL": {"RUNNING", "COMPLETED", "CANCELLED", "BLOCKED"}, "BLOCKED": {"PENDING", "CANCELLED"}, "FAILED": {"PENDING", "CANCELLED"}, "CACHED": {"COMPLETED", "RUNNING", "CANCELLED"}, "COMPLETED": set(), "CANCELLED": set(), "SKIPPED": set()}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f"JSON number out of range: {text[:40]}")
    return value


def _reject_constant(text: str) -> None:
    raise ValueError(f"non-JSON constant: {text}")


def load_json(text: str) -> Any:
    """``json.loads`` that refuses NaN, the infinities and overflowing numbers such as ``1e999``."""
    return json.loads(text, parse_float=_finite_float, parse_constant=_reject_constant)


def sha256(value: bytes | Any) -> str:
    return hashlib.sha256(value if isinstance(value, bytes) else canonical(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_file_hash(path: Path, expected_sha256: str) -> bool:
    """Compare a file with a declared SHA-256 without accepting malformed input."""
    if len(expected_sha256) != 64 or any(character not in "0123456789abcdefABCDEF" for character in expected_sha256):
        raise ValueError("expected hash must be a SHA-256 hexadecimal string")
    return file_hash(path).casefold() == expected_sha256.casefold()


def _inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve(strict=False).relative_to(parent.resolve(strict=False))
        return True
    except ValueError:
        return False


@dataclass(frozen=True)
class ResourceProfile:
    """CPU, memory and process count are limits of one Job Object, shared by every worker of a wave.

    ``max_processes`` is a ceiling: a wave is limited to what its tasks actually need.  The two
    free-memory floors are host conditions to start and to keep running; zero means none declared.
    """
    name: str; cpu_percent: int; worker_memory_mb: int; max_tasks: int; timeout_minutes: int; enforced: bool = False
    max_processes: int = 8; min_free_start_mb: int = 0; min_free_run_mb: int = 0


PROFILES = {"economic": ResourceProfile("economic", 25, 512, 1, 15, min_free_start_mb=2048, min_free_run_mb=1024), "balanced": ResourceProfile("balanced", 50, 2048, 2, 30), "intensive": ResourceProfile("intensive", 80, 4096, 4, 60)}


@dataclass(frozen=True)
class Config:
    workspace_root: Path
    original_source_roots: tuple[Path, ...]
    private_record_roots: tuple[Path, ...]
    profile: ResourceProfile
    allow_workspace_creation: bool = False

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> "Config":
        profile = raw.get("resource_profile", "economic")
        if profile not in PROFILES: raise ValueError(f"unknown resource profile: {profile}")
        workspace_raw = Path(raw["workspace_root"]).expanduser()
        protected_raw = tuple(Path(x).expanduser() for x in (*raw.get("original_source_roots", ()), *raw.get("private_record_roots", ())))
        if not workspace_raw.is_absolute() or any(not item.is_absolute() for item in protected_raw): raise ValueError("workspace and protected roots must be absolute")
        make = lambda values: tuple(Path(x).expanduser().resolve(strict=False) for x in values)
        result = cls(workspace_raw.resolve(strict=False), make(raw.get("original_source_roots", ())), make(raw.get("private_record_roots", ())), PROFILES[profile], bool(raw.get("allow_workspace_creation", False)))
        result.validate(); return result

    @classmethod
    def from_json(cls, path: Path) -> "Config":
        return cls.from_mapping(load_json(Path(path).read_text(encoding="utf-8")))

    def validate(self) -> None:
        for protected in self.original_source_roots + self.private_record_roots:
            if _inside(self.workspace_root, protected) or _inside(protected, self.workspace_root): raise ValueError("workspace overlaps protected root")

    def output(self, area: str, name: str = "") -> Path:
        if area not in WORKSPACE_AREAS: raise ValueError("unknown workspace area")
        relative_name = Path(name)
        if relative_name.is_absolute() or ".." in relative_name.parts: raise ValueError("output name must not traverse directories")
        path = (self.workspace_root / area / name).resolve(strict=False)
        if not _inside(path, self.workspace_root): raise ValueError("output outside workspace")
        if any(_inside(path, root) for root in self.original_source_roots + self.private_record_roots): raise ValueError("output overlaps protected root")
        return path


@dataclass(frozen=True)
class ModuleManifest:
    module_id: str; implementation_version: str; capabilities: tuple[str, ...]; input_formats: tuple[str, ...]; output_formats: tuple[str, ...]
    dependencies: tuple[str, ...] = (); configuration: dict[str, Any] = field(default_factory=dict); resource_limits: dict[str, Any] = field(default_factory=dict)
    validation_levels: tuple[str, ...] = (); supports_checkpoints: bool = False; supports_cancellation: bool = False; contract_version: str = CONTRACT_VERSION; schema_version: str = SCHEMA_VERSION
    def validate(self) -> None:
        if not self.module_id or any(c.isspace() for c in self.module_id): raise ValueError("invalid module id")
        if not self.contract_version.startswith("0.") or not self.schema_version.startswith("0."): raise ValueError("TK-00 contracts are 0.x")
        if len(set(self.capabilities)) != len(self.capabilities): raise ValueError("duplicate capabilities")
        if len(set(self.dependencies)) != len(self.dependencies): raise ValueError("duplicate dependencies")
        if self.module_id in self.dependencies: raise ValueError("circular self-dependency")
        if any(level not in {f"V{x:02d}" for x in range(1, 11)} for level in self.validation_levels): raise ValueError("invalid validation level")
    def as_dict(self) -> dict[str, Any]: self.validate(); return asdict(self)


class Registry:
    def __init__(self) -> None: self._items: dict[str, ModuleManifest] = {}
    def register(self, item: ModuleManifest) -> None:
        item.validate()
        if item.module_id in self._items: raise ValueError("duplicate module id")
        if set(item.dependencies) - set(self._items): raise ValueError("unregistered dependency")
        self._items[item.module_id] = item
    def list(self) -> tuple[ModuleManifest, ...]: return tuple(self._items[k] for k in sorted(self._items))


@dataclass(frozen=True)
class Provenance:
    source_reference: str; source_sha256: str; extractor_id: str; extractor_version: str; configuration_hash: str
    def validate(self) -> None:
        hashes = (self.source_sha256, self.configuration_hash)
        if any(len(digest) != 64 or any(character not in "0123456789abcdefABCDEF" for character in digest) for digest in hashes): raise ValueError("provenance hashes must be SHA-256 hexadecimal strings")


@dataclass(frozen=True)
class IREnvelope:
    ir_id: str; original_id: str; category: str; schema_version: str; provenance: Provenance; payload: dict[str, Any]; unknown: dict[str, Any]
    dependencies: tuple[str, ...] = (); limitations: tuple[str, ...] = (); evidence_class: str = "EXPERIMENTAL"; fidelity_result: str = "NOT_TESTED"; extensions: dict[str, Any] = field(default_factory=dict)
    def as_dict(self) -> dict[str, Any]:
        self.provenance.validate()
        if not self.unknown or self.evidence_class not in EVIDENCE or self.fidelity_result not in FIDELITY: raise ValueError("IR must preserve unknown values and valid classifications")
        return {"ir_id": self.ir_id, "original_id": self.original_id, "category": self.category, "schema_version": self.schema_version, "provenance": asdict(self.provenance), "payload": self.payload, "unknown": self.unknown, "dependencies": list(self.dependencies), "limitations": list(self.limitations), "classifications": {"evidence": self.evidence_class, "fidelity": self.fidelity_result}, "extensions": self.extensions}


@dataclass
class Task:
    task_id: str; state: str = "PENDING"; cancellation_requested: bool = False; checkpoint_hash: str | None = None
    def transition(self, target: str) -> None:
        if target not in OPERATING or target not in TRANSITIONS[self.state]: raise ValueError(f"invalid transition: {self.state}->{target}")
        self.state = target
    def cancel(self) -> None:
        if self.state in {"COMPLETED", "CANCELLED", "SKIPPED"}: raise ValueError("terminal task")
        self.cancellation_requested = True
    def checkpoint(self, digest: str) -> None:
        if len(digest) != 64: raise ValueError("checkpoint requires SHA-256")
        self.checkpoint_hash = digest


def demo() -> dict[str, Any]:
    registry = Registry(); registry.register(ModuleManifest("synthetic.validator", "0.1.0", ("validate",), ("json",), ("report",), validation_levels=("V01", "V02"))); registry.register(ModuleManifest("synthetic.batch", "0.1.0", ("batch", "checkpoint"), ("json",), ("report",), dependencies=("synthetic.validator",), supports_checkpoints=True, supports_cancellation=True))
    ir = IREnvelope("synthetic:001", "fixture:001", "synthetic", "0.1", Provenance("synthetic://fixture", "a" * 64, "synthetic.fixture", "0.1.0", "b" * 64), {"known": 7}, {"opaque_reference": "synthetic://unknown/001"}, limitations=("Synthetic fixture only.",)).as_dict()
    payload = {"schema_version": "0.1", "modules": [x.as_dict() for x in registry.list()], "ir": ir}
    return {**payload, "integrity": {"algorithm": "sha256", "payload_hash": sha256(ir)}, "result_hash": sha256(payload)}
