"""Motor retomavel da CI local (CI-RES-01-A) com invalidacao seletiva opcional (CI-RES-01-B).

Reutiliza primitivas de `toolkit.core.foundation`, `toolkit.batch.processor` e `game/tools/contained.py`
sem dependencias externas adicionais. Persiste estado, checkpoints e artefatos fora do repositorio.
A invalidacao seletiva (`selective=True`) fica em `ci_selective.py`; sem ela o comportamento e o da 01-A.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

sys.dont_write_bytecode = True

TOOLS_DIR = Path(__file__).resolve().parent
GAME_ROOT = TOOLS_DIR.parent
REPO_ROOT = GAME_ROOT.parent

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import ci_selective  # noqa: E402
import contained  # noqa: E402
from toolkit.core.foundation import canonical, file_hash, load_json, sha256, verify_file_hash  # noqa: E402

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_BLOCKED = 75
EXIT_PAUSED = 76

ASSEMBLIES = (
    "Rea.Core",
    "Rea.Contracts",
    "Rea.Headless",
    "Rea.Persistence",
    "Rea.SaveTool",
    "Rea.SimLab",
    "Rea.SimTool",
    "Rea.ClientHost",
)
TEST_ASSEMBLIES = ("Rea.Core.Tests", "Rea.Persistence.Tests", "Rea.SimLab.Tests")
PROJECTS = 11
HEADLESS_SCENARIOS = (
    "walk",
    "battle",
    "field",
    "terrain-field",
    "region-walk",
    "behaviour-fight",
    "combat-fight",
    "abilities-fight",
    "items-fight",
    "loot-fight",
    "drops-fight",
    "world-fight",
    "quests-fight",
    "vitality-fight",
    "trainer-fight",
    "merchant-fight",
    "travel-fight",
    "long-travel",
    "crafting-fight",
)
INVALID_FIXTURES = (
    "leaves-world",
    "v2-not-enough-energy",
    "v3-attack-too-soon",
    "v4-jump-in-the-air",
    "v4-overlapping-entities",
    "v6-cast-through-a-wall",
    "v6-attack-not-known",
    "v7-on-cooldown",
    "v7-effect-with-code",
    "v8-no-room-to-unequip",
    "v8-level-too-low",
    "v8-more-than-fits",
    "v9-inventory-full",
    "v9-drop-out-of-reach",
    "v9-nothing-to-collect",
    "v9-unknown-drop",
    "v10-unknown-drop",
    "v10-fetch-without-room",
    "v11-capacity-below-reservation",
    "v12-npc-on-an-entity",
    "v12-talk-out-of-reach",
    "v12-condition-not-met",
    "v12-claim-nothing-pending",
    "v13-no-unlocked-haven",
    "v13-haven-on-an-npc",
    "v13-defeated-hero-acts",
    "v14-learn-without-talk",
    "v14-learn-from-another-npc",
    "v14-learn-without-gold",
    "v14-learn-without-items",
    "v14-use-before-learning",
    "v15-resale-at-a-profit",
    "v15-buy-without-gold",
    "v15-buy-without-room",
    "v15-sell-equipped",
    "v15-sell-what-a-quest-needs",
    "v15-repeated-request",
    "v16-move-onto-a-body",
    "v16-move-onto-an-npc",
    "v16-move-outside-the-world",
    "v16-move-onto-the-wall",
    "v16-move-by-a-creature",
    "v16-resume-nothing",
    "v16-resume-a-walking-travel",
    "v16-move-too-far",
    "v17-range-beyond-limit",
    "v17-search-beyond-limit",
    "v17-move-onto-the-wall",
    "v17-move-exhausted",
    "v16-move-beyond-thirty",
    "v18-craft-bought-to-sell-even",
    "v18-recipes-in-a-circle",
    "v18-craft-repeated-request",
    "v18-craft-what-a-quest-needs",
    "v18-craft-without-room",
)
IGNORED_TREE_DIRS = frozenset({"bin", "obj", ".venv", "artifacts", "__pycache__", ".godot", ".git"})


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def default_state_dir() -> Path:
    override = os.environ.get("REA_CI_STATE")
    if override:
        return Path(override).expanduser().resolve(strict=False)
    local_app = os.environ.get("LOCALAPPDATA")
    base = Path(local_app) if local_app else (Path.home() / "AppData" / "Local")
    return (base / "Rea" / "ci-state").resolve(strict=False)


def ensure_outside_repo(path: Path, repo_root: Path = REPO_ROOT) -> Path:
    resolved = path.resolve(strict=False)
    repo_resolved = repo_root.resolve(strict=False)
    try:
        resolved.relative_to(repo_resolved)
    except ValueError:
        return resolved
    raise contained.Blocked(f"BLOCKED: ci-state directory must stay outside repository: {resolved}")


def atomic_write_bytes(destination: Path, data: bytes) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
    with tmp.open("wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, destination)


def atomic_write_json(destination: Path, value: Any) -> None:
    atomic_write_bytes(destination, json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def read_json(path: Path) -> Any:
    return load_json(path.read_text(encoding="utf-8"))


class StateLock:
    """Lock exclusivo no kernel sobre `coordinator.guard` (liberado pelo SO em crash/reinicio)."""

    def __init__(self, state_dir: Path) -> None:
        self.path = state_dir / "coordinator.guard"
        self.handle: int | None = None

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = os.open(self.path, os.O_CREAT | os.O_RDWR)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            os.close(handle)
            raise contained.Blocked("BLOCKED: another CI coordinator is already running for this state_dir") from error
        self.handle = handle

    def release(self) -> None:
        if self.handle is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                try:
                    os.lseek(self.handle, 0, os.SEEK_SET)
                    msvcrt.locking(self.handle, msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            else:
                import fcntl

                fcntl.flock(self.handle, fcntl.LOCK_UN)
        finally:
            os.close(self.handle)
            self.handle = None

    def __enter__(self) -> "StateLock":
        self.acquire()
        return self

    def __exit__(self, *_: object) -> None:
        self.release()


def _find_conventional_python() -> str:
    candidates = [
        os.environ.get("REA_PYTHON"),
        getattr(sys, "_base_executable", None),
        sys.executable,
    ]
    for candidate in candidates:
        if candidate and not contained.packaged_path(candidate) and Path(candidate).is_file():
            return str(Path(candidate).resolve())
    local_app = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    for pattern in ("Programs/Python/Python313/python.exe", "Programs/Python/Python312/python.exe"):
        probe = local_app / pattern
        if probe.is_file():
            return str(probe.resolve())
    for root in (Path("C:/Python313/python.exe"), Path("C:/Python312/python.exe")):
        if root.is_file():
            return str(root.resolve())
    raise contained.Blocked("BLOCKED: conventional python.exe not found; set REA_PYTHON")


def _find_dotnet() -> str:
    candidates = [
        os.environ.get("REA_DOTNET"),
        shutil.which("dotnet"),
        r"C:\Program Files\dotnet\dotnet.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(Path(candidate).resolve())
    raise contained.Blocked("BLOCKED: dotnet.exe not found; set REA_DOTNET")


def _find_godot() -> str | None:
    candidate = os.environ.get("REA_GODOT") or shutil.which("godot")
    if candidate and Path(candidate).is_file():
        return str(Path(candidate).resolve())
    return None


def resolve_tools() -> dict[str, str | None]:
    python_exe = _find_conventional_python()
    dotnet_exe = _find_dotnet()
    godot_exe = _find_godot()
    pydeps = os.environ.get("REA_PYDEPS")
    os.environ["REA_PYTHON"] = python_exe
    os.environ["REA_DOTNET"] = dotnet_exe
    if godot_exe:
        os.environ["REA_GODOT"] = godot_exe
    os.environ.update({
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        "DOTNET_NOLOGO": "1",
        "TESTINGPLATFORM_TELEMETRY_OPTOUT": "1",
        "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1",
        "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
        "DOTNET_CLI_USE_MSBUILD_SERVER": "0",
        "MSBUILDDISABLENODEREUSE": "1",
        "DOTNET_gcServer": "0",
        "DOTNET_ROOT": str(Path(dotnet_exe).parent),
    })
    return {
        "python": python_exe,
        "dotnet": dotnet_exe,
        "godot": godot_exe,
        "pydeps": str(Path(pydeps).resolve()) if pydeps else None,
    }


def compute_source_tree_hash(repo_root: Path = REPO_ROOT) -> str:
    entries: list[list[Any]] = []
    for base_name in ("game", "toolkit"):
        base_dir = repo_root / base_name
        if not base_dir.exists():
            continue
        for current, dirs, files in os.walk(base_dir):
            dirs[:] = sorted(d for d in dirs if d not in IGNORED_TREE_DIRS)
            for filename in sorted(files):
                full = Path(current) / filename
                rel = full.relative_to(repo_root).as_posix()
                entries.append([rel, full.stat().st_size, file_hash(full)])
    return sha256(entries)


def compute_tools_fingerprint(tools: dict[str, str | None]) -> dict[str, Any]:
    fp: dict[str, Any] = {}
    for name in ("python", "dotnet", "godot"):
        path_str = tools.get(name)
        if path_str and Path(path_str).is_file():
            fp[name] = {"path": contained.same_file(path_str), "sha256": file_hash(Path(path_str))}
        else:
            fp[name] = None
    return fp


def compute_deps_fingerprint(game_root: Path = GAME_ROOT, pydeps: str | None = None) -> str:
    items: list[list[str]] = []
    fixed = (
        game_root / "global.json",
        game_root / "Directory.Build.props",
        game_root / "Rea.slnx",
        game_root / "tools" / "requirements.lock",
    )
    for p in fixed:
        if p.is_file():
            items.append([p.relative_to(game_root).as_posix(), file_hash(p)])
    for pattern in ("*.csproj", "packages.lock.json"):
        for p in sorted(game_root.rglob(pattern)):
            if any(part in IGNORED_TREE_DIRS for part in p.parts):
                continue
            items.append([p.relative_to(game_root).as_posix(), file_hash(p)])
    if pydeps and Path(pydeps).is_dir():
        for p in sorted(Path(pydeps).rglob("RECORD")):
            items.append([f"pydeps/{p.relative_to(pydeps).as_posix()}", file_hash(p)])
    return sha256(items)


def compute_env_fingerprint(reproducible: bool, godot_enabled: bool) -> str:
    return sha256({
        "reproducible": reproducible,
        "godot_enabled": godot_enabled,
        "platform": platform.system(),
        "machine": platform.machine(),
        "profile": "economic",
    })


def read_git_head(repo_root: Path = REPO_ROOT) -> str:
    return read_git_identity(repo_root)["git_head"]


def read_git_identity(repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """Resolve once for new runs; historical manifests keep their original identity."""
    reason = ""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD^{commit}"], cwd=repo_root,
            capture_output=True, text=True, encoding="ascii", errors="replace", timeout=5, check=False,
        )
        head = result.stdout.strip()
        if result.returncode != 0:
            reason = f"git_resolution_failed_exit_{result.returncode}"
        elif len(head) not in (40, 64) or any(c not in "0123456789abcdefABCDEF" for c in head):
            reason = "invalid_git_object_id"
        else:
            return {"git_head": head.lower(), "git_head_status": "VERIFIED", "git_head_reason": ""}
    except subprocess.TimeoutExpired:
        reason = "git_resolution_timeout"
    except OSError:
        reason = "git_unavailable_or_unreadable_repository"
    return {"git_head": "UNVERIFIED", "git_head_status": "UNVERIFIED", "git_head_reason": reason}


def git_identity_fields(manifest: dict[str, Any]) -> dict[str, str]:
    """Legacy identity is reported as recorded, without retrospective verification."""
    return {
        "git_head_status": manifest.get("git_head_status", "UNVERIFIED"),
        "git_head_reason": manifest.get("git_head_reason", "legacy_manifest_without_resolution_metadata"),
    }


def dll_path(root: Path, project: str, folder: str = "src") -> Path:
    return root / folder / project / "bin" / "Release" / "net10.0" / f"{project}.dll"


def assembly_digests(root: Path) -> dict[str, str]:
    return {name: file_hash(dll_path(root, name)) for name in ASSEMBLIES}


def build_output_paths(root: Path = GAME_ROOT) -> list[Path]:
    paths = [dll_path(root, name) for name in ASSEMBLIES]
    paths += [dll_path(root, name, "tests") for name in TEST_ASSEMBLIES]
    return paths


@dataclass
class StepSpec:
    index: int
    step_id: str
    args_fn: Callable[[], list[Any]]
    cwd: Path = GAME_ROOT
    expected: int = 0
    declared_outputs: tuple[Path, ...] = ()
    seeded_inputs: tuple[Path, ...] = ()
    # A seed normally lives beside its input as `<input>.seed`.  A later
    # stage may instead consume a named, immutable snapshot produced by an
    # earlier stage; `seed_sources` maps input -> snapshot in that case.
    seed_sources: tuple[tuple[Path, Path], ...] = ()
    post_hook: Callable[[bytes, bytes], None] | None = None
    skip_reason: str | None = None


def _seed_path(path: Path) -> Path:
    return Path(str(path) + ".seed")


def _save_seeds(paths: tuple[Path, ...]) -> None:
    for path in paths:
        _save_seed(path, _seed_path(path))


def _save_seed(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise contained.Blocked(f"BLOCKED: cannot create seed from missing input: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def _restore_seeds(paths: tuple[Path, ...], seed_sources: tuple[tuple[Path, Path], ...] = ()) -> None:
    sources = {input_path.resolve(strict=False): seed for input_path, seed in seed_sources}
    for path in paths:
        seed = sources.get(path.resolve(strict=False), _seed_path(path))
        if not seed.is_file():
            raise contained.Blocked(f"BLOCKED: missing seed file for step input: {seed}")
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(path) + suffix)
            if sidecar.is_file():
                sidecar.unlink()
        shutil.copyfile(seed, path)


def _clean_declared_outputs(paths: tuple[Path, ...], preserve: tuple[Path, ...] = ()) -> None:
    preserved = {p.resolve(strict=False) for p in preserve}
    for path in paths:
        if path.resolve(strict=False) in preserved:
            continue
        if path.is_file():
            path.unlink()
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(path) + suffix)
            if sidecar.is_file():
                sidecar.unlink()


def _check_control(run_dir: Path) -> str | None:
    ctrl_path = run_dir / "control.json"
    if not ctrl_path.is_file():
        return None
    try:
        data = read_json(ctrl_path)
    except Exception:
        return None
    return data.get("action")


def _clear_control(run_dir: Path) -> None:
    ctrl_path = run_dir / "control.json"
    if ctrl_path.is_file():
        ctrl_path.unlink()


def wait_for_memory_if_needed(
    run_dir: Path,
    manifest: dict[str, Any],
    memory_wait_seconds: int,
    poll_interval: float = 5.0,
) -> bool:
    """Garante piso >= 2048 MiB (ECONOMIC) antes da etapa. Retorna False se pausou por memoria ou control."""
    floor = contained.ECONOMIC.start_free_mb
    free = contained.free_mb()
    if free >= floor:
        return True
    if memory_wait_seconds <= 0:
        manifest["status"] = "PAUSED"
        manifest["reason"] = f"LOW_MEMORY_PRE_STEP ({free:.0f} MiB < {floor} MiB)"
        atomic_write_json(run_dir / "manifest.json", manifest)
        return False

    manifest["status"] = "WAITING_MEMORY"
    manifest["reason"] = f"LOW_MEMORY_PRE_STEP ({free:.0f} MiB < {floor} MiB)"
    atomic_write_json(run_dir / "manifest.json", manifest)

    deadline = time.monotonic() + memory_wait_seconds
    consecutive_ok = 0
    while True:
        action = _check_control(run_dir)
        if action in ("pause_after_step", "pause_now", "stop"):
            _clear_control(run_dir)
            manifest["status"] = "PAUSED"
            manifest["reason"] = f"USER_PAUSE_WHILE_WAITING_MEMORY ({action})"
            atomic_write_json(run_dir / "manifest.json", manifest)
            return False
        free = contained.free_mb()
        if free >= floor:
            consecutive_ok += 1
            if consecutive_ok >= 2:
                manifest["status"] = "RUNNING"
                manifest["reason"] = ""
                atomic_write_json(run_dir / "manifest.json", manifest)
                return True
        else:
            consecutive_ok = 0
        if time.monotonic() >= deadline:
            manifest["status"] = "PAUSED"
            manifest["reason"] = f"LOW_MEMORY_PRE_STEP ({free:.0f} MiB < {floor} MiB after {memory_wait_seconds}s)"
            atomic_write_json(run_dir / "manifest.json", manifest)
            return False
        time.sleep(min(poll_interval, max(0.1, deadline - time.monotonic())))


def build_step_plan(
    tools: dict[str, str | None],
    artifacts_dir: Path,
    repro_dir: Path,
    reproducible: bool,
    game_root: Path = GAME_ROOT,
) -> list[StepSpec]:
    dotnet = tools["dotnet"]
    python = tools["python"]
    engine = tools.get("godot")
    assert dotnet and python

    RESTORE_FLAGS = ["-m:1", "-nodeReuse:false"]
    BUILD_FLAGS = ["-c", "Release", "--nologo", "-m:1", "-nodeReuse:false", "-p:UseSharedCompilation=false"]

    specs: list[StepSpec] = []
    idx = 0

    def add(
        step_id: str,
        args_fn: Callable[[], list[Any]],
        *,
        cwd: Path = game_root,
        expected: int = 0,
        declared_outputs: tuple[Path, ...] = (),
        seeded_inputs: tuple[Path, ...] = (),
        seed_sources: tuple[tuple[Path, Path], ...] = (),
        post_hook: Callable[[bytes, bytes], None] | None = None,
        skip_reason: str | None = None,
    ) -> None:
        nonlocal idx
        idx += 1
        specs.append(
            StepSpec(
                index=idx,
                step_id=step_id,
                args_fn=args_fn,
                cwd=cwd,
                expected=expected,
                declared_outputs=declared_outputs,
                seeded_inputs=seeded_inputs,
                seed_sources=seed_sources,
                post_hook=post_hook,
                skip_reason=skip_reason,
            )
        )

    add("sdk", lambda: [dotnet, "--version"])
    add("restore", lambda: [dotnet, "restore", "Rea.slnx", "--locked-mode", "--disable-parallel", *RESTORE_FLAGS])

    projects = re.findall(r'<Project Path="([^"]+)"', (game_root / "Rea.slnx").read_text(encoding="utf-8"))
    vuln_dir = artifacts_dir / "vuln"
    vuln_outputs: list[Path] = []
    for project in projects:
        stem = Path(project).stem
        out_file = vuln_dir / f"{stem}.json"
        vuln_outputs.append(out_file)

        def _make_vuln_hook(target: Path) -> Callable[[bytes, bytes], None]:
            def _hook(out: bytes, _: bytes) -> None:
                part = json.loads(out)
                if part.get("problems") or len(part.get("projects", [])) != 1:
                    raise SystemExit(f"CI failed: vulnerability audit incomplete for {target.stem}: {part.get('problems')}")
                vulnerable = [
                    pkg["id"]
                    for proj in part["projects"]
                    for fw in proj.get("frameworks", [])
                    for kind in ("topLevelPackages", "transitivePackages")
                    for pkg in fw.get(kind, [])
                    if pkg.get("vulnerabilities")
                ]
                if vulnerable:
                    raise SystemExit(f"CI failed: vulnerable packages {sorted(set(vulnerable))}")
                atomic_write_bytes(target, out)

            return _hook

        add(
            f"vulnerabilities {stem}",
            lambda p=project: [dotnet, "list", p, "package", "--vulnerable", "--include-transitive", "--format", "json"],
            declared_outputs=(out_file,),
            post_hook=_make_vuln_hook(out_file),
        )

    add(
        "build",
        lambda: [dotnet, "build", "Rea.slnx", "--no-restore", "--no-incremental", *BUILD_FLAGS],
        declared_outputs=tuple(build_output_paths(game_root)),
    )
    add("tests", lambda: [dotnet, dll_path(game_root, "Rea.Core.Tests", "tests")])
    add("persistence-tests", lambda: [dotnet, dll_path(game_root, "Rea.Persistence.Tests", "tests")])
    add("simlab-tests", lambda: [dotnet, dll_path(game_root, "Rea.SimLab.Tests", "tests")])
    add("contained-tests", lambda: [python, "-I", "-B", "tools/test_contained.py"])
    add("ci-resume-tests", lambda: [python, "-I", "-B", "tools/test_ci_resume.py"])
    add("ci-selective-tests", lambda: [python, "-I", "-B", "tools/test_ci_selective.py"])
    add("validator-tests", lambda: [python, "-I", "-B", "tools/test_validate_contracts.py"])

    headless_dir = artifacts_dir / "headless"
    validation_results: list[Path] = []
    for scenario in HEADLESS_SCENARIOS:
        r1 = headless_dir / f"{scenario}-run1.json"
        r2 = headless_dir / f"{scenario}-run2.json"

        def _write_out(target: Path) -> Callable[[bytes, bytes], None]:
            return lambda out, _: atomic_write_bytes(target, out)

        def _compare_pair(p1: Path, p2: Path, name: str) -> Callable[[bytes, bytes], None]:
            def _hook(out: bytes, _: bytes) -> None:
                atomic_write_bytes(p2, out)
                if p1.read_bytes() != p2.read_bytes():
                    raise SystemExit(f"CI failed: two processes gave different results for {name}")

            return _hook

        add(
            f"headless-{scenario}-1",
            lambda s=scenario: [dotnet, dll_path(game_root, "Rea.Headless"), f"fixtures/valid/{s}.json"],
            declared_outputs=(r1,),
            post_hook=_write_out(r1),
        )
        add(
            f"headless-{scenario}-2",
            lambda s=scenario: [dotnet, dll_path(game_root, "Rea.Headless"), f"fixtures/valid/{s}.json"],
            declared_outputs=(r2,),
            post_hook=_compare_pair(r1, r2, scenario),
        )
        validation_results.extend([r1, r2])

    for name in INVALID_FIXTURES:
        rej = headless_dir / f"rejected-{name}.json"
        add(
            f"headless-rejects-{name}",
            lambda n=name: [dotnet, dll_path(game_root, "Rea.Headless"), f"fixtures/invalid/{n}.json"],
            expected=2,
            declared_outputs=(rej,),
            post_hook=lambda out, _, t=rej: atomic_write_bytes(t, out),
        )
        validation_results.append(rej)

    saves = artifacts_dir / "saves"
    add(
        "interruption",
        lambda: [python, "-I", "-B", "tools/test_interruption.py", dotnet, saves],
        declared_outputs=(saves / "resume.json", saves / "interrupted.db", saves / "migrated.db", saves / "converted.db"),
    )
    validation_results += [saves / "resume.json", saves / "interrupted.db", saves / "migrated.db", saves / "converted.db"]

    client = artifacts_dir / "client"
    gui_seed = _seed_path(client / "gui-saves.db")
    gui_robustness_seed = client / "gui-saves.robustness.db.seed"
    add(
        "client-end-to-end",
        lambda: [python, "-I", "-B", "tools/test_client.py", dotnet, client],
        declared_outputs=(client / "client-result.json", client / "gui-recover-expected.json", gui_seed),
        post_hook=lambda _, __: _save_seeds((client / "gui-saves.db",)),
    )
    validation_results.append(client / "client-result.json")

    field = artifacts_dir / "field"
    add(
        "spatial-end-to-end",
        lambda: [python, "-I", "-B", "tools/test_spatial.py", dotnet, field],
        declared_outputs=(field / "field-result.json", field / "field-saves.db", field / "field-gui-expected.json", _seed_path(field / "field-gui.db")),
        post_hook=lambda _, __: _save_seeds((field / "field-gui.db",)),
    )
    validation_results += [field / "field-result.json", field / "field-saves.db"]

    terrain = artifacts_dir / "terrain"
    add(
        "terrain-end-to-end",
        lambda: [python, "-I", "-B", "tools/test_terrain.py", dotnet, terrain],
        declared_outputs=(terrain / "terrain-result.json", terrain / "terrain-saves.db", terrain / "terrain-migration.db", terrain / "terrain-gui-expected.json", _seed_path(terrain / "terrain-gui.db")),
        post_hook=lambda _, __: _save_seeds((terrain / "terrain-gui.db",)),
    )
    validation_results += [terrain / "terrain-result.json", terrain / "terrain-saves.db", terrain / "terrain-migration.db"]

    region = artifacts_dir / "region"
    add("region-end-to-end", lambda: [python, "-I", "-B", "tools/test_region.py", dotnet, region], declared_outputs=(region / "region-result.json", region / "region-saves.db"))
    validation_results += [region / "region-result.json", region / "region-saves.db"]

    behaviour = artifacts_dir / "behaviour"
    add("behaviour-end-to-end", lambda: [python, "-I", "-B", "tools/test_behaviour.py", dotnet, behaviour], declared_outputs=(behaviour / "behaviour-result.json", behaviour / "behaviour-saves.db", behaviour / "behaviour-migration.db"))
    validation_results += [behaviour / "behaviour-result.json", behaviour / "behaviour-saves.db", behaviour / "behaviour-migration.db"]

    combat = artifacts_dir / "combat"
    add("combat-end-to-end", lambda: [python, "-I", "-B", "tools/test_combat.py", dotnet, combat], declared_outputs=(combat / "combat-result.json", combat / "combat-saves.db", combat / "combat-migration.db"))
    validation_results += [combat / "combat-result.json", combat / "combat-saves.db", combat / "combat-migration.db"]

    abilities = artifacts_dir / "abilities"
    add("abilities-end-to-end", lambda: [python, "-I", "-B", "tools/test_abilities.py", dotnet, abilities], declared_outputs=(abilities / "abilities-result.json", abilities / "abilities-saves.db", abilities / "abilities-migration.db"))
    validation_results += [abilities / "abilities-result.json", abilities / "abilities-saves.db", abilities / "abilities-migration.db"]

    items = artifacts_dir / "items"
    add("items-end-to-end", lambda: [python, "-I", "-B", "tools/test_items.py", dotnet, items], declared_outputs=(items / "items-result.json", items / "items-saves.db", items / "items-migration.db"))
    validation_results += [items / "items-result.json", items / "items-saves.db", items / "items-migration.db"]

    loot = artifacts_dir / "loot"
    add("loot-end-to-end", lambda: [python, "-I", "-B", "tools/test_loot.py", dotnet, loot], declared_outputs=(loot / "loot-result.json", loot / "loot-saves.db", loot / "loot-migration.db"))
    validation_results += [loot / "loot-result.json", loot / "loot-saves.db", loot / "loot-migration.db"]

    drops = artifacts_dir / "drops"
    add("drops-end-to-end", lambda: [python, "-I", "-B", "tools/test_drops.py", dotnet, drops], declared_outputs=(drops / "drops-result.json", drops / "drops-saves.db", drops / "drops-migration.db"))
    validation_results += [drops / "drops-result.json", drops / "drops-saves.db", drops / "drops-migration.db"]

    world = artifacts_dir / "world"
    world_gui = world / "world-gui.db"
    world_gui_seed = _seed_path(world_gui)
    add(
        "world-end-to-end",
        lambda: [python, "-I", "-B", "tools/test_world.py", dotnet, world],
        declared_outputs=(world / "world-result.json", world / "world-saves.db", world / "world-migration.db", world_gui_seed),
        post_hook=lambda _, __: _save_seed(world_gui, world_gui_seed),
    )
    validation_results += [world / "world-result.json", world / "world-saves.db", world / "world-migration.db"]

    quests = artifacts_dir / "quests"
    add("quests-end-to-end", lambda: [python, "-I", "-B", "tools/test_quests.py", dotnet, quests], declared_outputs=(quests / "quests-result.json", quests / "quests-saves.db", quests / "quests-migration.db"))
    validation_results += [quests / "quests-result.json", quests / "quests-saves.db", quests / "quests-migration.db"]

    vitality = artifacts_dir / "vitality"
    add("vitality-end-to-end", lambda: [python, "-I", "-B", "tools/test_vitality.py", dotnet, vitality], declared_outputs=(vitality / "vitality-result.json", vitality / "vitality-saves.db", vitality / "vitality-migration.db"))
    validation_results += [vitality / "vitality-result.json", vitality / "vitality-saves.db", vitality / "vitality-migration.db"]

    trainer = artifacts_dir / "trainer"
    add("trainer-end-to-end", lambda: [python, "-I", "-B", "tools/test_trainer.py", dotnet, trainer], declared_outputs=(trainer / "trainer-result.json", trainer / "trainer-saves.db", trainer / "trainer-migration.db"))
    validation_results += [trainer / "trainer-result.json", trainer / "trainer-saves.db", trainer / "trainer-migration.db"]

    merchant = artifacts_dir / "merchant"
    add("merchant-end-to-end", lambda: [python, "-I", "-B", "tools/test_merchant.py", dotnet, merchant], declared_outputs=(merchant / "merchant-result.json", merchant / "merchant-saves.db", merchant / "merchant-migration.db"))
    validation_results += [merchant / "merchant-result.json", merchant / "merchant-saves.db", merchant / "merchant-migration.db"]

    travel = artifacts_dir / "travel"  # LOTE055-A; a etapa no Godot (LOTE055-B) vem depois da suíte da mercadora, que a semeia
    add("travel-end-to-end", lambda: [python, "-I", "-B", "tools/test_travel.py", dotnet, travel], declared_outputs=(travel / "travel-result.json", travel / "travel-saves.db", travel / "travel-migration.db"))
    validation_results += [travel / "travel-result.json", travel / "travel-saves.db", travel / "travel-migration.db"]

    long_travel = artifacts_dir / "long-travel"  # LOTE058-A: headless e ClientHost; o cliente Godot (LOTE058-B) vem adiante
    long_travel_outputs = (long_travel / "long-travel-result.json", long_travel / "long-travel-saves.db", long_travel / "long-travel-migration.db")
    add("long-travel-end-to-end", lambda: [python, "-I", "-B", "tools/test_long_travel.py", dotnet, long_travel], declared_outputs=long_travel_outputs)
    validation_results += long_travel_outputs

    crafting = artifacts_dir / "crafting"  # LOTE060-A: headless e ClientHost; o cliente Godot (LOTE060-B) vem adiante
    crafting_outputs = (crafting / "crafting-result.json", crafting / "crafting-saves.db", crafting / "crafting-migration.db")
    add("crafting-end-to-end", lambda: [python, "-I", "-B", "tools/test_crafting.py", dotnet, crafting], declared_outputs=crafting_outputs)
    validation_results += crafting_outputs

    godot_skip = None if engine else "REA_GODOT is not set"

    def add_godot(
        step_id: str,
        args_fn: Callable[[], list[Any]],
        outs: tuple[Path, ...] = (),
        seeds: tuple[Path, ...] = (),
        seed_sources: tuple[tuple[Path, Path], ...] = (),
    ) -> None:
        add(
            step_id,
            args_fn,
            declared_outputs=outs,
            seeded_inputs=seeds,
            seed_sources=seed_sources,
            skip_reason=godot_skip,
        )

    robustness = ["--suite", "robustness", "--saves", client / "gui-saves.db", "--expected", client / "gui-recover-expected.json"]
    for name, extra, outs, seeds, hook in (
        ("first", [], (client / "godot-first.json",), (), None),
        ("second", ["--appearance", client / "other-appearance.json"], (client / "godot-second.json",), (), None),
        # The robustness run consumes the baseline and produces a distinct
        # immutable snapshot for the final checker.  Reusing gui_seed here
        # would invalidate client-end-to-end's checkpoint on every resume.
        ("robustness", robustness, (client / "godot-robustness.json", gui_robustness_seed), (client / "gui-saves.db",), lambda _, __: _save_seed(client / "gui-saves.db", gui_robustness_seed)),
        ("movement", ["--suite", "movement"], (client / "godot-movement.json",), (), None),
    ):
        add(
            f"godot-{name}",
            lambda n=name, ex=extra: [engine, "--headless", "--path", game_root / "client", "res://main.tscn", "--", "--dotnet", dotnet, "--report", client / f"godot-{n}.json", *ex],
            declared_outputs=outs,
            seeded_inputs=seeds,
            post_hook=hook,
            skip_reason=godot_skip,
        )
    add_godot(
        "client-godot-check",
        lambda: [python, "-I", "-B", "tools/test_client.py", dotnet, client, "--godot"],
        outs=(client / "gui-saves.db",),
        seeds=(client / "gui-saves.db",),
        seed_sources=((client / "gui-saves.db", gui_robustness_seed),),
    )

    persistence = ["--suite", "persistence", "--saves", field / "field-gui.db", "--expected", field / "field-gui-expected.json"]
    for name, extra, outs, seeds in (
        ("first", [], (field / "godot-field-first.json",), ()),
        ("second", ["--appearance", client / "other-appearance.json"], (field / "godot-field-second.json",), ()),
        ("spatial", ["--suite", "spatial"], (field / "godot-field-spatial.json",), ()),
        ("persistence", persistence, (field / "godot-field-persistence.json", field / "field-gui.db"), (field / "field-gui.db",)),
    ):
        add_godot(
            f"godot-field-{name}",
            lambda n=name, ex=extra: [engine, "--headless", "--path", game_root / "client", "res://field.tscn", "--", "--dotnet", dotnet, "--report", field / f"godot-field-{n}.json", *ex],
            outs,
            seeds,
        )
    add_godot("spatial-godot-check", lambda: [python, "-I", "-B", "tools/test_spatial.py", dotnet, field, "--godot"])

    gui = ["--suite", "terrain-persistence", "--saves", terrain / "terrain-gui.db", "--expected", terrain / "terrain-gui-expected.json"]
    for name, extra, outs, seeds in (
        ("terrain", ["--suite", "terrain", "--scenario", terrain / "terrain-static-scenario.json", "--static", "1"], (terrain / "godot-terrain.json",), ()),
        ("terrain-persistence", gui, (terrain / "godot-terrain-persistence.json", terrain / "terrain-gui.db"), (terrain / "terrain-gui.db",)),
    ):
        add_godot(
            f"godot-{name}",
            lambda n=name, ex=extra: [engine, "--headless", "--path", game_root / "client", "--", "--dotnet", dotnet, "--report", terrain / f"godot-{n}.json", *ex],
            outs,
            seeds,
        )
    add_godot("terrain-godot-check", lambda: [python, "-I", "-B", "tools/test_terrain.py", dotnet, terrain, "--godot"])

    region_gui = ["--suite", "region-persistence", "--saves", region / "region-gui.db", "--scenario", game_root / "client" / "region-scenario.json"]
    for name, extra, outs in (
        ("region", ["--suite", "region", "--scenario", region / "region-static-scenario.json", "--static", "1"], (region / "godot-region.json",)),
        ("humanoid", ["--suite", "humanoid", "--scenario", region / "region-static-scenario.json", "--static", "1", "--random-ticks", "3000"], (region / "godot-humanoid.json",)),
        ("creatures", ["--suite", "creatures", "--scenario", region / "region-fight-scenario.json", "--static", "1", "--fight", "1", "--random-ticks", "3000", "--saves", region / "region-creatures.db"], (region / "godot-creatures.json", region / "region-creatures.db")),
        ("region-persistence", region_gui, (region / "godot-region-persistence.json", region / "region-gui.db")),
    ):
        add_godot(
            f"godot-{name}",
            lambda n=name, ex=extra: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", region / f"godot-{n}.json", *ex],
            outs,
        )
    add_godot("region-godot-check", lambda: [python, "-I", "-B", "tools/test_region.py", dotnet, region, "--godot"])

    add_godot("godot-behaviour", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", behaviour / "godot-behaviour.json", "--suite", "behaviour", "--scenario", game_root / "client" / "region-behavior-scenario.json", "--saves", behaviour / "behaviour-gui.db"], (behaviour / "godot-behaviour.json", behaviour / "behaviour-gui.db"))
    add_godot("godot-combat", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", combat / "godot-combat.json", "--suite", "combat", "--scenario", game_root / "client" / "region-combat-scenario.json", "--saves", combat / "combat-gui.db"], (combat / "godot-combat.json", combat / "combat-gui.db"))
    add_godot("godot-abilities", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", abilities / "godot-abilities.json", "--suite", "abilities", "--scenario", game_root / "client" / "region-abilities-scenario.json", "--saves", abilities / "abilities-gui.db"], (abilities / "godot-abilities.json", abilities / "abilities-gui.db"))
    add_godot("godot-items", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", items / "godot-items.json", "--suite", "items", "--scenario", game_root / "client" / "region-items-scenario.json", "--saves", items / "items-gui.db"], (items / "godot-items.json", items / "items-gui.db"))
    add_godot("godot-gear", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", items / "godot-gear.json", "--suite", "gear", "--scenario", game_root / "client" / "region-items-scenario.json", "--saves", items / "gear-gui.db"], (items / "godot-gear.json", items / "gear-gui.db"))
    add_godot("godot-loot", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", loot / "godot-loot.json", "--suite", "loot", "--scenario", game_root / "client" / "region-loot-scenario.json", "--saves", loot / "loot-gui.db"], (loot / "godot-loot.json", loot / "loot-gui.db"))
    add_godot("godot-drops", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", drops / "godot-drops.json", "--suite", "drops", "--scenario", game_root / "client" / "region-drops-scenario.json", "--saves", drops / "drops-gui.db"], (drops / "godot-drops.json", drops / "drops-gui.db"))
    add_godot("godot-drops-crowd", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", drops / "godot-drops-crowd.json", "--suite", "drops-crowd", "--scenario", drops / "drops-crowd-scenario.json", "--saves", drops / "drops-crowd-gui.db"], (drops / "godot-drops-crowd.json",))
    add_godot(
        "godot-world",
        lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", world / "godot-world.json", "--suite", "world", "--scenario", game_root / "client" / "region-world-scenario.json", "--slot", "full", "--saves", world_gui],
        (world / "godot-world.json", world_gui),
        (world_gui,),
        ((world_gui, world_gui_seed),),
    )
    add_godot("godot-quests", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", quests / "godot-quests.json", "--suite", "quests", "--scenario", game_root / "client" / "region-quests-scenario.json", "--saves", quests / "quests-gui.db"], (quests / "godot-quests.json", quests / "quests-gui.db"))
    add_godot("godot-vitality", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", vitality / "godot-vitality.json", "--suite", "vitality", "--scenario", game_root / "client" / "region-vitality-scenario.json", "--saves", vitality / "vitality-gui.db"], (vitality / "godot-vitality.json", vitality / "vitality-gui.db"))
    journey = artifacts_dir / "journey"
    add_godot("godot-journey", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", journey / "godot-journey.json", "--suite", "journey", "--scenario", game_root / "client" / "region-journey-scenario.json", "--saves", journey / "journey-gui.db"], (journey / "godot-journey.json", journey / "journey-gui.db"))
    add_godot("godot-trainer", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", trainer / "godot-trainer.json", "--suite", "trainer", "--scenario", game_root / "client" / "region-trainer-scenario.json", "--saves", trainer / "trainer-gui.db"], (trainer / "godot-trainer.json", trainer / "trainer-gui.db"))
    add_godot("godot-merchant", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", merchant / "godot-merchant.json", "--suite", "merchant", "--scenario", game_root / "client" / "region-merchant-scenario.json", "--saves", merchant / "merchant-gui.db"], (merchant / "godot-merchant.json", merchant / "merchant-gui.db"))
    ui = artifacts_dir / "ui"
    add_godot("godot-ui-foundation", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", ui / "godot-ui-foundation.json", "--suite", "ui-foundation", "--scenario", game_root / "client" / "region-merchant-scenario.json", "--saves", ui / "ui-gui.db"], (ui / "godot-ui-foundation.json", ui / "ui-gui.db"))
    # LOTE055-B: o banco começa como o que a suíte da mercadora deixou (save 0.15.0), para o F7 do cliente convertê-lo.
    travel_gui = travel / "travel-gui.db"
    add_godot(
        "godot-travel",
        lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", travel / "godot-travel.json", "--suite", "travel", "--scenario", game_root / "client" / "region-travel-scenario.json", "--saves", travel_gui, "--legacy-save", "1"],
        (travel / "godot-travel.json", travel_gui),
        (travel_gui,),
        ((travel_gui, merchant / "merchant-gui.db"),),
    )
    # LOTE058-B: cópia do banco que a suíte do 0.16.0 deixou (save 0.15.0 com viagem em andamento); o original não é tocado.
    long_travel_gui = long_travel / "long-travel-gui.db"
    add_godot(
        "godot-long-travel",
        lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", long_travel / "godot-long-travel.json", "--suite", "long-travel", "--scenario", game_root / "client" / "region-long-travel-scenario.json", "--saves", long_travel_gui, "--legacy-save", "1"],
        (long_travel / "godot-long-travel.json", long_travel_gui),
        (long_travel_gui,),
        ((long_travel_gui, travel_gui),),
    )
    # LOTE060-B: cópia do banco que a suíte do 0.17.0 deixou (save "long-travel"), para o F7 convertê-lo; o original não é tocado.
    crafting_gui = crafting / "crafting-gui.db"
    add_godot(
        "godot-crafting",
        lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", crafting / "godot-crafting.json", "--suite", "crafting", "--scenario", game_root / "client" / "region-crafting-scenario.json", "--saves", crafting_gui, "--legacy-save", "1"],
        (crafting / "godot-crafting.json", crafting_gui),
        (crafting_gui,),
        ((crafting_gui, long_travel_gui),),
    )
    npc = artifacts_dir / "npc"  # LOTE061: clique, seleção e identidade dos personagens sobre o cenário 0.18.0, com o próprio banco
    add_godot("godot-npc", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", npc / "godot-npc.json", "--suite", "npc", "--scenario", game_root / "client" / "region-crafting-scenario.json", "--saves", npc / "npc-gui.db"], (npc / "godot-npc.json", npc / "npc-gui.db"))
    hud = artifacts_dir / "hud"  # LOTE062: o HUD responsivo sobre o cenário 0.18.0, com o próprio banco
    add_godot("godot-hud", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", hud / "godot-hud.json", "--suite", "hud", "--scenario", game_root / "client" / "region-crafting-scenario.json", "--saves", hud / "hud-gui.db"], (hud / "godot-hud.json", hud / "hud-gui.db"))
    obs = artifacts_dir / "obs"  # LOTE062-B: o registro de observabilidade sobre o cenário 0.18.0, com o próprio banco e a própria pasta
    add_godot("godot-obs", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", obs / "godot-observability.json", "--suite", "observability", "--scenario", game_root / "client" / "region-crafting-scenario.json", "--saves", obs / "obs-gui.db", "--obs", "on", "--obs-dir", obs / "logs"], (obs / "godot-observability.json", obs / "godot-observability.json.obs.jsonl", obs / "godot-observability.json.logs.json", obs / "obs-gui.db"))  # o pacote .logs.json é o que obs-godot-check lê: assim o checkpoint cobre os registros
    add_godot("obs-godot-check", lambda: [python, "-I", "-B", "tools/test_obs_report.py", dotnet, obs, "--godot", engine])
    minimap =artifacts_dir / "minimap"  # LOTE056: o minimapa sobre o mesmo cenário 0.16.0, com o próprio banco
    add_godot("godot-minimap", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", minimap / "godot-minimap.json", "--suite", "minimap", "--scenario", game_root / "client" / "region-travel-scenario.json", "--saves", minimap / "minimap-gui.db"], (minimap / "godot-minimap.json", minimap / "minimap-gui.db"))
    region_map = artifacts_dir / "region-map"  # LOTE057: o mapa regional sobre o mesmo cenário, com o próprio banco
    add_godot("godot-region-map", lambda: [engine, "--headless", "--path", game_root / "client", "res://region.tscn", "--", "--dotnet", dotnet, "--report", region_map / "godot-region-map.json", "--suite", "region-map", "--scenario", game_root / "client" / "region-travel-scenario.json", "--saves", region_map / "region-map-gui.db"], (region_map / "godot-region-map.json", region_map / "region-map-gui.db"))

    if engine:
        validation_results.extend([
            behaviour / "behaviour-gui.db",
            combat / "combat-gui.db",
            abilities / "abilities-gui.db",
            items / "items-gui.db",
            items / "gear-gui.db",
            loot / "loot-gui.db",
            drops / "drops-gui.db",
            world / "world-gui.db",
            quests / "quests-gui.db",
            vitality / "vitality-gui.db",
            journey / "journey-gui.db",
            trainer / "trainer-gui.db",
            merchant / "merchant-gui.db",
            ui / "ui-gui.db",
            travel_gui,
            long_travel_gui,
            crafting_gui,
            npc / "npc-gui.db",
            hud / "hud-gui.db",
            obs / "obs-gui.db",
            minimap / "minimap-gui.db",
            region_map / "region-map-gui.db",
        ])

    add("independent-validation", lambda: [python, "-I", "-B", "tools/validate_contracts.py", *validation_results])

    lab = artifacts_dir / "simlab"
    add("simlab-end-to-end", lambda: [python, "-I", "-B", "tools/test_simlab.py", dotnet, lab], declared_outputs=(lab / "report.json", lab / "replay-0-3.json", lab / "headless-0-3.json"))
    add(
        "independent-simlab-validation",
        lambda: [
            python, "-I", "-B", "tools/validate_simlab.py", "simlab/duel-basic.json",
            lab / "report.json", "--replay", "0", "3", lab / "replay-0-3.json", "--replay", "0", "3", lab / "headless-0-3.json",
        ],
    )

    if reproducible:
        copy = repro_dir / "other-path" / "game"

        def _prep_and_restore() -> list[Any]:
            if copy.exists():
                shutil.rmtree(copy)
            shutil.copytree(game_root, copy, ignore=shutil.ignore_patterns(*IGNORED_TREE_DIRS))
            return [dotnet, "restore", "Rea.slnx", "--locked-mode", "--disable-parallel", *RESTORE_FLAGS]

        def _verify_repro(_: bytes, __: bytes) -> None:
            first, second = assembly_digests(game_root), assembly_digests(copy)
            if first != second:
                raise SystemExit(f"CI failed: build is not reproducible: {second}")

        add("clean-restore", _prep_and_restore, cwd=copy)
        add(
            "clean-build",
            lambda: [dotnet, "build", "Rea.slnx", "--no-restore", *BUILD_FLAGS],
            cwd=copy,
            declared_outputs=tuple(build_output_paths(copy)),
            post_hook=_verify_repro,
        )

    return specs


def checkpoint_filename(spec: StepSpec) -> str:
    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", spec.step_id)
    return f"{spec.index:03d}-{safe_id}.json"


def verify_checkpoint(cp_path: Path, spec: StepSpec) -> dict[str, Any]:
    try:
        data = read_json(cp_path)
    except Exception as error:
        raise contained.Blocked(f"BLOCKED: unreadable checkpoint for step {spec.index} ({spec.step_id}): {cp_path}") from error
    if data.get("step_index") != spec.index or data.get("step_id") != spec.step_id:
        raise contained.Blocked(f"BLOCKED: checkpoint mismatch at {cp_path.name}")
    if "record_sha256" in data and not ci_selective.seal_ok(data):
        raise contained.Blocked(f"BLOCKED: checkpoint seal invalid for step {spec.index} ({spec.step_id}): {cp_path}")
    if data.get("skipped"):
        return data
    digests = data.get("output_digests", {})
    for out_path in spec.declared_outputs:
        key = str(out_path)
        expected = digests.get(key)
        if not expected or not out_path.is_file() or not verify_file_hash(out_path, expected):
            raise contained.Blocked(f"BLOCKED: missing or altered artifact for step {spec.index} ({spec.step_id}): {out_path}")
    return data


def _build_compact_summary(
    manifest: dict[str, Any],
    steps_records: list[dict[str, Any]],
    cached_count: int,
    ran_count: int,
    failed_step: dict[str, Any] | None = None,
) -> dict[str, Any]:
    measures_list = [r.get("measures", {}) for r in steps_records if not r.get("skipped") and r.get("measures")]
    elapsed_s = round(sum(m.get("seconds", 0.0) for m in measures_list), 1)
    cpu_s = round(sum(m.get("cpu_seconds", 0.0) for m in measures_list), 2)
    min_free = min((m.get("free_mib_lowest") for m in measures_list if "free_mib_lowest" in m), default=None)
    max_job = max((m.get("peak_job_mib") for m in measures_list if "peak_job_mib" in m), default=None)
    max_sup = max((m.get("peak_supervisor_mib") for m in measures_list if "peak_supervisor_mib" in m), default=None)
    leftovers = sum(m.get("leftover_processes", 0) for m in measures_list)
    summary: dict[str, Any] = {
        "run_id": manifest["run_id"],
        "status": manifest["status"],
        "reason": manifest.get("reason", ""),
        "profile": manifest["profile"],
        "reproducible": manifest["reproducible"],
        "git_head": manifest["git_head"],
        **git_identity_fields(manifest),
        "done": len(steps_records),
        "total": manifest["total_steps"],
        "cached": cached_count,
        "ran": ran_count,
        "reused": sum(1 for r in steps_records if r.get("reused")),
        "selective": bool(manifest.get("selective")),
        "baseline": manifest.get("baseline_run"),
        "elapsed_s": elapsed_s,
        "cpu_s": cpu_s,
        "min_free_mib": min_free,
        "max_job_mib": max_job,
        "max_sup_mib": max_sup,
        "leftovers": leftovers,
    }
    if failed_step:
        summary["failed_step"] = failed_step
    return summary


def _write_reports(
    run_dir: Path,
    manifest: dict[str, Any],
    steps_records: list[dict[str, Any]],
    cached_count: int,
    ran_count: int,
    sdk_version: str = "",
    failed_step: dict[str, Any] | None = None,
) -> dict[str, Any]:
    compact = _build_compact_summary(manifest, steps_records, cached_count, ran_count, failed_step)
    atomic_write_json(run_dir / "summary.compact.json", compact)
    atomic_write_json(
        run_dir / "report-full.json",
        {
            "sdk": sdk_version,
            "result": manifest["status"],
            "manifest": manifest,
            "steps": steps_records,
        },
    )
    return compact


def _validate_manifest_for_resume(
    manifest: dict[str, Any],
    *,
    source_hash: str,
    env_fp: str,
    tools_fp: dict[str, Any],
    deps_fp: str,
    reproducible: bool,
) -> None:
    checks = (
        ("source_tree_hash", manifest.get("source_tree_hash") == source_hash),
        ("env_fingerprint", manifest.get("env_fingerprint") == env_fp),
        ("tools_fingerprint", manifest.get("tools_fingerprint") == tools_fp),
        ("deps_fingerprint", manifest.get("deps_fingerprint") == deps_fp),
        ("reproducible", manifest.get("reproducible") == reproducible),
        ("profile", manifest.get("profile") == "economic"),
    )
    mismatches = [name for name, ok in checks if not ok]
    if mismatches:
        raise contained.Blocked(
            "BLOCKED: cannot resume because inputs changed ("
            + ", ".join(mismatches)
            + "); run reset or start a new run"
        )


def _format_compact_line(compact: dict[str, Any]) -> str:
    base = (
        f"CI {compact['status']} run={compact['run_id']} "
        f"steps={compact['done']}/{compact['total']} cached={compact['cached']} ran={compact['ran']} "
        f"reused={compact.get('reused', 0)} "
        f"elapsed={compact['elapsed_s']}s min_free={compact['min_free_mib']}MiB max_job={compact['max_job_mib']}MiB"
    )
    if compact.get("reason"):
        base += f" reason={compact['reason']}"
    head = compact.get("git_head", "UNVERIFIED")
    base += f" head={head[:12] if compact.get('git_head_status') == 'VERIFIED' else head}"
    if compact.get("git_head_reason"):
        base += f" head_reason={compact['git_head_reason']}"
    return base


def _cleanup_active_step(
    run_dir: Path,
    specs_by_index: dict[int, StepSpec],
    selective_ctx: "ci_selective.SelectiveContext | None" = None,
) -> None:
    active_path = run_dir / "active-step.json"
    if not active_path.is_file():
        return
    try:
        active = read_json(active_path)
    except Exception as error:
        raise contained.Blocked(f"BLOCKED: unreadable active-step marker: {active_path}") from error
    idx = active.get("step_index")
    if active.get("mode") == "reuse":
        # Um reuso interrompido avanca a partir do armazenamento de objetos da propria execucao
        # (ja verificado antes de tocar os artefatos); se nao for possivel, a retomada bloqueia.
        spec = specs_by_index.get(idx)
        if spec is None or spec.step_id != active.get("step_id") or selective_ctx is None:
            raise contained.Blocked(f"BLOCKED: cannot recover interrupted reuse at step {idx}")
        try:
            record = selective_ctx.apply(spec, dict(active["record"]), run_dir / "logs")
        except (ci_selective.Unprovable, OSError, KeyError) as error:
            raise contained.Blocked(f"BLOCKED: interrupted reuse of step {idx} cannot be completed: {error}") from error
        record["completed_at"] = utc_now()
        record["recovered"] = True
        atomic_write_json(run_dir / "checkpoints" / checkpoint_filename(spec), ci_selective.seal(record))
        active_path.unlink(missing_ok=True)
        return
    if idx in specs_by_index:
        _clean_declared_outputs(specs_by_index[idx].declared_outputs)
    active_path.unlink(missing_ok=True)


def _make_selective_context(
    run_dir: Path,
    artifacts_dir: Path,
    repro_dir: Path,
    repo_root: Path,
    game_root: Path,
    tools: dict[str, str | None],
    tools_fp: dict[str, Any],
    deps_fp: str,
    godot_enabled: bool,
    enabled: bool,
    baseline_dir: Path | None,
) -> ci_selective.SelectiveContext:
    return ci_selective.SelectiveContext(
        run_dir=run_dir,
        artifacts_dir=artifacts_dir,
        repro_dir=repro_dir,
        repo_root=repo_root,
        game_root=game_root,
        tools=tools,
        tools_fp=tools_fp,
        deps_fp=deps_fp,
        godot_enabled=godot_enabled,
        profile_repr=repr(contained.ECONOMIC),
        enabled=enabled,
        baseline_dir=baseline_dir,
    )


def run_ci(
    *,
    mode: str = "start",
    reproducible: bool = False,
    state_dir: Path | None = None,
    compact_output: bool = True,
    memory_wait_seconds: int = 60,
    step_runner: Callable[[list[Any], Path], tuple[int, bytes, bytes, dict[str, Any]]] | None = None,
    plan_builder: Callable[[dict[str, str | None], Path, Path, bool], list[StepSpec]] | None = None,
    selective: bool = False,
    selective_roots: tuple[Path, Path] | None = None,
) -> tuple[int, dict[str, Any]]:
    if selective and reproducible:
        raise contained.Blocked("BLOCKED: --selective cannot be combined with --reproducible; reproducible runs execute every step")
    resolved_state = ensure_outside_repo(state_dir or default_state_dir())
    tools = resolve_tools()
    repo_root_sel, game_root_sel = selective_roots or (REPO_ROOT, GAME_ROOT)
    runner = step_runner or (lambda args, cwd: contained.run(args, cwd, contained.ECONOMIC))
    builder = plan_builder or (lambda t, art, rep, repro: build_step_plan(t, art, rep, repro, GAME_ROOT))

    source_hash = compute_source_tree_hash()
    tools_fp = compute_tools_fingerprint(tools)
    deps_fp = compute_deps_fingerprint(GAME_ROOT, tools.get("pydeps"))
    godot_enabled = bool(tools.get("godot"))
    env_fp = compute_env_fingerprint(reproducible, godot_enabled)

    with StateLock(resolved_state):
        current_ptr = resolved_state / "current-run.json"
        if mode == "start":
            if current_ptr.is_file():
                ptr = read_json(current_ptr)
                prev_dir = resolved_state / "runs" / ptr["run_id"]
                prev_manifest_path = prev_dir / "manifest.json"
                if prev_manifest_path.is_file():
                    prev_status = read_json(prev_manifest_path).get("status")
                    if prev_status in ("PAUSED", "WAITING_MEMORY", "FAILED", "BLOCKED", "RUNNING"):
                        raise contained.Blocked(
                            f"BLOCKED: existing run {ptr['run_id']} has status {prev_status}; use resume or reset first"
                        )
            run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
            run_dir = resolved_state / "runs" / run_id
            artifacts_dir = run_dir / "artifacts"
            repro_dir = run_dir / "repro-copy"
            cp_dir = run_dir / "checkpoints"
            logs_dir = run_dir / "logs"
            for d in (artifacts_dir, cp_dir, logs_dir):
                d.mkdir(parents=True, exist_ok=True)
            specs = builder(tools, artifacts_dir, repro_dir, reproducible)
            baseline_dir = ci_selective.find_baseline(resolved_state, run_id) if selective else None
            manifest = {
                "run_id": run_id,
                "selective": selective,
                "selective_schema": ci_selective.SCHEMA,
                "baseline_run": baseline_dir.name if baseline_dir else None,
                "created_at": utc_now(),
                "status": "RUNNING",
                "reason": "",
                "profile": "economic",
                "reproducible": reproducible,
                "godot_enabled": godot_enabled,
                **read_git_identity(),
                "source_tree_hash": source_hash,
                "env_fingerprint": env_fp,
                "tools_fingerprint": tools_fp,
                "deps_fingerprint": deps_fp,
                "total_steps": len(specs),
            }
            atomic_write_json(run_dir / "manifest.json", manifest)
            atomic_write_json(current_ptr, {"run_id": run_id})
            selective_ctx = _make_selective_context(
                run_dir, artifacts_dir, repro_dir, repo_root_sel, game_root_sel, tools, tools_fp, deps_fp,
                godot_enabled, selective, baseline_dir,
            )
        elif mode == "resume":
            if not current_ptr.is_file():
                raise contained.Blocked("BLOCKED: no active or paused CI run found; use start")
            ptr = read_json(current_ptr)
            run_id = ptr["run_id"]
            run_dir = resolved_state / "runs" / run_id
            manifest = read_json(run_dir / "manifest.json")
            if manifest.get("status") == "PASSED":
                compact = read_json(run_dir / "summary.compact.json")
                print(_format_compact_line(compact))
                return EXIT_PASS, compact
            reproducible = bool(manifest["reproducible"])
            env_fp = compute_env_fingerprint(reproducible, godot_enabled)
            artifacts_dir = run_dir / "artifacts"
            repro_dir = run_dir / "repro-copy"
            cp_dir = run_dir / "checkpoints"
            logs_dir = run_dir / "logs"
            try:
                _validate_manifest_for_resume(
                    manifest,
                    source_hash=source_hash,
                    env_fp=env_fp,
                    tools_fp=tools_fp,
                    deps_fp=deps_fp,
                    reproducible=reproducible,
                )
                specs = builder(tools, artifacts_dir, repro_dir, reproducible)
                selective = bool(manifest.get("selective"))
                baseline_name = manifest.get("baseline_run")
                baseline_dir = resolved_state / "runs" / baseline_name if isinstance(baseline_name, str) and baseline_name else None
                if baseline_dir is not None and not baseline_dir.is_dir():
                    baseline_dir = None
                selective_ctx = _make_selective_context(
                    run_dir, artifacts_dir, repro_dir, repo_root_sel, game_root_sel, tools, tools_fp, deps_fp,
                    godot_enabled, selective, baseline_dir,
                )
                _cleanup_active_step(run_dir, {s.index: s for s in specs}, selective_ctx)
            except contained.Blocked as blocked:
                msg = contained.describe(blocked)
                manifest["status"] = "BLOCKED"
                manifest["reason"] = msg[:300]
                atomic_write_json(run_dir / "manifest.json", manifest)
                records = _checkpoint_records(run_dir)
                failed = {"step_index": None, "step_id": "resume", "error": msg[:400]}
                compact = _write_reports(run_dir, manifest, records, len(records), 0, failed_step=failed)
                print(_format_compact_line(compact))
                return EXIT_BLOCKED, compact
            manifest["status"] = "RUNNING"
            manifest["reason"] = ""
            atomic_write_json(run_dir / "manifest.json", manifest)
        else:
            raise ValueError(f"unsupported run mode: {mode}")

        steps_records: list[dict[str, Any]] = []
        cached_count = 0
        ran_count = 0
        sdk_version = ""

        def _record_failure(
            spec: StepSpec,
            error: BaseException,
            *,
            out_log: Path | None = None,
            err_log: Path | None = None,
        ) -> tuple[int, dict[str, Any]]:
            manifest["status"] = "FAILED"
            manifest["reason"] = str(error)[:300]
            atomic_write_json(run_dir / "manifest.json", manifest)
            tail = ""
            if (err_log and err_log.is_file()) or (out_log and out_log.is_file()):
                raw = (err_log.read_bytes() if err_log and err_log.is_file() else b"") + (out_log.read_bytes() if out_log and out_log.is_file() else b"")
                tail = "\n".join(contained.text(raw).strip().splitlines()[-20:])
            failed = {
                "step_index": spec.index,
                "step_id": spec.step_id,
                "error": str(error)[:400],
            }
            if out_log:
                failed["out_log"] = str(out_log)
            if err_log:
                failed["err_log"] = str(err_log)
            compact = _write_reports(run_dir, manifest, steps_records, cached_count, ran_count, sdk_version, failed)
            print(_format_compact_line(compact))
            if tail:
                print(tail)
            return EXIT_FAIL, compact

        def _record_interrupted(spec: StepSpec) -> tuple[int, dict[str, Any]]:
            # Leave active-step.json in place so resume removes any partial
            # outputs and restores the required seed before retrying.
            manifest["status"] = "PAUSED"
            manifest["reason"] = "COORDINATOR_INTERRUPTED"
            atomic_write_json(run_dir / "manifest.json", manifest)
            failed = {"step_index": spec.index, "step_id": spec.step_id, "error": "KeyboardInterrupt"}
            compact = _write_reports(run_dir, manifest, steps_records, cached_count, ran_count, sdk_version, failed)
            print(_format_compact_line(compact))
            return EXIT_PAUSED, compact

        def _record_blocked(spec: StepSpec, blocked: contained.Blocked) -> tuple[int, dict[str, Any]]:
            msg = contained.describe(blocked)
            low_mem = "free memory fell" in msg or "the Economic profile needs" in msg
            manifest["status"] = "PAUSED" if low_mem else "BLOCKED"
            manifest["reason"] = "LOW_MEMORY_DURING_STEP" if low_mem else msg[:300]
            atomic_write_json(run_dir / "manifest.json", manifest)
            failed = {"step_index": spec.index, "step_id": spec.step_id, "error": msg[:400]}
            compact = _write_reports(run_dir, manifest, steps_records, cached_count, ran_count, sdk_version, failed)
            print(_format_compact_line(compact))
            return (EXIT_PAUSED if low_mem else EXIT_BLOCKED), compact

        for spec in specs:
            cp_path = cp_dir / checkpoint_filename(spec)
            if cp_path.is_file():
                try:
                    rec = verify_checkpoint(cp_path, spec)
                except contained.Blocked as blocked:
                    return _record_blocked(spec, blocked)
                steps_records.append(rec)
                cached_count += 1
                if spec.step_id == "sdk":
                    out_log = Path(rec.get("stdout_log", ""))
                    if out_log.is_file():
                        sdk_version = out_log.read_text(encoding="utf-8", errors="replace").strip()
                continue

            action = _check_control(run_dir)
            if action in ("pause_after_step", "pause_now", "stop"):
                _clear_control(run_dir)
                manifest["status"] = "PAUSED"
                manifest["reason"] = f"USER_PAUSE ({action})"
                atomic_write_json(run_dir / "manifest.json", manifest)
                compact = _write_reports(run_dir, manifest, steps_records, cached_count, ran_count, sdk_version)
                print(_format_compact_line(compact))
                return EXIT_PAUSED, compact

            if spec.skip_reason is not None:
                rec = {
                    "step_index": spec.index,
                    "step_id": spec.step_id,
                    "skipped": True,
                    "skip_reason": spec.skip_reason,
                    "completed_at": utc_now(),
                }
                atomic_write_json(cp_path, ci_selective.seal(rec))
                steps_records.append(rec)
                continue

            # Invalidacao seletiva (CI-RES-01-B): prova dos insumos antes de qualquer preparacao.
            observation = selective_ctx.begin_step(spec, sdk_version)
            reuse_record, reuse_reason = selective_ctx.plan_reuse(spec, observation)
            if reuse_record is not None:
                try:
                    selective_ctx.stage(reuse_record)
                except (ci_selective.Unprovable, OSError) as error:
                    reuse_record = None
                    observation.reason = f"reuse staging failed, step executed: {error}"
                except KeyboardInterrupt:
                    return _record_interrupted(spec)
            if reuse_record is not None:
                try:
                    atomic_write_json(
                        run_dir / "active-step.json",
                        {"step_index": spec.index, "step_id": spec.step_id, "mode": "reuse", "started_at": utc_now(), "record": reuse_record},
                    )
                    selective_ctx.apply(spec, reuse_record, logs_dir)
                    reuse_record["completed_at"] = utc_now()
                    atomic_write_json(cp_path, ci_selective.seal(reuse_record))
                    (run_dir / "active-step.json").unlink(missing_ok=True)
                except KeyboardInterrupt:
                    return _record_interrupted(spec)
                except (ci_selective.Unprovable, OSError) as error:
                    # O marcador permanece: a retomada conclui o reuso a partir dos objetos verificados.
                    return _record_blocked(spec, contained.Blocked(f"BLOCKED: reuse of {spec.step_id} interrupted: {error}"))
                steps_records.append(reuse_record)
                if not compact_output:
                    print(f"== [{spec.index:03d}/{manifest['total_steps']}] {spec.step_id}: REUSED from {reuse_record['reused_from']['run_id']}")
                if _check_control(run_dir) in ("pause_after_step", "pause_now", "stop"):
                    _clear_control(run_dir)
                    manifest["status"] = "PAUSED"
                    manifest["reason"] = "USER_PAUSE_AFTER_STEP"
                    atomic_write_json(run_dir / "manifest.json", manifest)
                    compact = _write_reports(run_dir, manifest, steps_records, cached_count, ran_count, sdk_version)
                    print(_format_compact_line(compact))
                    return EXIT_PAUSED, compact
                continue
            if not observation.reason:
                observation.reason = reuse_reason

            if not wait_for_memory_if_needed(run_dir, manifest, memory_wait_seconds):
                compact = _write_reports(run_dir, manifest, steps_records, cached_count, ran_count, sdk_version)
                print(_format_compact_line(compact))
                return EXIT_PAUSED, compact

            # Preparation is part of the step transaction.  In particular, a
            # missing seed must persist BLOCKED rather than escape and leave a
            # stale RUNNING manifest.
            try:
                _clean_declared_outputs(spec.declared_outputs, preserve=spec.seeded_inputs)
                if spec.seeded_inputs:
                    _restore_seeds(spec.seeded_inputs, spec.seed_sources)
                atomic_write_json(
                    run_dir / "active-step.json",
                    {"step_index": spec.index, "step_id": spec.step_id, "started_at": utc_now()},
                )
            except contained.Blocked as blocked:
                (run_dir / "active-step.json").unlink(missing_ok=True)
                return _record_blocked(spec, blocked)
            except Exception as exc:
                (run_dir / "active-step.json").unlink(missing_ok=True)
                return _record_failure(spec, exc)

            out_log = logs_dir / f"{spec.index:03d}-{re.sub(r'[^A-Za-z0-9._-]+', '_', spec.step_id)}.out"
            err_log = logs_dir / f"{spec.index:03d}-{re.sub(r'[^A-Za-z0-9._-]+', '_', spec.step_id)}.err"

            try:
                args = spec.args_fn()
                code, out, err, measures = runner(args, spec.cwd)
                atomic_write_bytes(out_log, out)
                atomic_write_bytes(err_log, err)
                if code != spec.expected:
                    raise SystemExit(f"CI failed at {spec.step_id} (exit {code}, expected {spec.expected})")
                if b"SCRIPT ERROR" in out + err:
                    raise SystemExit(f"CI failed at {spec.step_id}: script error in the output")
                if spec.post_hook is not None:
                    spec.post_hook(out, err)
                output_digests = {}
                for p in spec.declared_outputs:
                    if not p.is_file():
                        raise contained.Blocked(f"BLOCKED: declared output missing after step {spec.step_id}: {p}")
                    output_digests[str(p)] = file_hash(p)
            except contained.Blocked as blocked:
                _clean_declared_outputs(spec.declared_outputs, preserve=spec.seeded_inputs)
                (run_dir / "active-step.json").unlink(missing_ok=True)
                return _record_blocked(spec, blocked)
            except KeyboardInterrupt:
                return _record_interrupted(spec)
            except (SystemExit, Exception) as exc:
                _clean_declared_outputs(spec.declared_outputs, preserve=spec.seeded_inputs)
                (run_dir / "active-step.json").unlink(missing_ok=True)
                return _record_failure(spec, exc, out_log=out_log, err_log=err_log)

            if spec.step_id == "sdk":
                sdk_version = contained.text(out).strip()

            rec = {
                "step_index": spec.index,
                "step_id": spec.step_id,
                "exit": code,
                "measures": measures,
                "output_digests": output_digests,
                "stdout_log": str(out_log),
                "stderr_log": str(err_log),
                "completed_at": utc_now(),
            }
            try:
                selective_ctx.finish_executed(spec, observation, rec, out_log, err_log)
            except Exception as exc:  # noqa: BLE001 - a contabilidade seletiva nunca reprova a etapa
                rec["selective"] = {"schema": ci_selective.SCHEMA, "decision": "RAN", "reusable": False, "reason": f"bookkeeping failed: {exc.__class__.__name__}"}
            try:
                atomic_write_json(cp_path, ci_selective.seal(rec))
                (run_dir / "active-step.json").unlink(missing_ok=True)
            except Exception as exc:
                _clean_declared_outputs(spec.declared_outputs, preserve=spec.seeded_inputs)
                (run_dir / "active-step.json").unlink(missing_ok=True)
                return _record_failure(spec, exc, out_log=out_log, err_log=err_log)
            steps_records.append(rec)
            ran_count += 1

            if not compact_output:
                print(f"== [{spec.index:03d}/{manifest['total_steps']}] {spec.step_id}: exit {code} {measures}")
            elif ran_count == 1 or spec.index % 20 == 0 or spec.index == manifest["total_steps"]:
                print(f"== [{spec.index:03d}/{manifest['total_steps']}] {spec.step_id}: OK ({measures.get('seconds', 0)}s)")

            if _check_control(run_dir) in ("pause_after_step", "pause_now", "stop"):
                _clear_control(run_dir)
                manifest["status"] = "PAUSED"
                manifest["reason"] = "USER_PAUSE_AFTER_STEP"
                atomic_write_json(run_dir / "manifest.json", manifest)
                compact = _write_reports(run_dir, manifest, steps_records, cached_count, ran_count, sdk_version)
                print(_format_compact_line(compact))
                return EXIT_PAUSED, compact

        manifest["status"] = "PASSED"
        manifest["reason"] = ""
        atomic_write_json(run_dir / "manifest.json", manifest)
        ci_selective.mark_passed(resolved_state, run_id, atomic_write_json)
        compact = _write_reports(run_dir, manifest, steps_records, cached_count, ran_count, sdk_version)
        print(_format_compact_line(compact))
        if not compact_output:
            print(json.dumps({"sdk": sdk_version, "result": "PASS", "steps": steps_records}))
        return EXIT_PASS, compact


def request_pause(state_dir: Path | None = None, *, immediate: bool = False) -> dict[str, Any]:
    resolved_state = ensure_outside_repo(state_dir or default_state_dir())
    current_ptr = resolved_state / "current-run.json"
    if not current_ptr.is_file():
        raise contained.Blocked("BLOCKED: no active CI run to pause")
    ptr = read_json(current_ptr)
    run_dir = resolved_state / "runs" / ptr["run_id"]
    action = "pause_now" if immediate else "pause_after_step"
    payload = {"action": action, "requested_at": utc_now()}
    atomic_write_json(run_dir / "control.json", payload)
    return {"run_id": ptr["run_id"], **payload}


def _checkpoint_records(run_dir: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    checkpoints = run_dir / "checkpoints"
    if not checkpoints.is_dir():
        return records
    for path in sorted(checkpoints.glob("*.json")):
        try:
            record = read_json(path)
        except Exception:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def _coordinator_is_live(state_dir: Path) -> bool:
    """A held StateLock is the only authoritative signal of a live coordinator."""
    lock = StateLock(state_dir)
    try:
        lock.acquire()
    except contained.Blocked:
        return True
    else:
        lock.release()
        return False


def query_status(state_dir: Path | None = None) -> dict[str, Any]:
    resolved_state = ensure_outside_repo(state_dir or default_state_dir())
    current_ptr = resolved_state / "current-run.json"
    if not current_ptr.is_file():
        return {"status": "IDLE", "state_dir": str(resolved_state)}
    ptr = read_json(current_ptr)
    run_dir = resolved_state / "runs" / ptr["run_id"]
    manifest_path = run_dir / "manifest.json"
    if manifest_path.is_file():
        m = read_json(manifest_path)
        # A process crash cannot execute its exception path.  Once its kernel
        # lock is gone, persist a resumable blocked state instead of reporting
        # a phantom RUNNING coordinator.
        if m.get("status") in ("RUNNING", "WAITING_MEMORY") and not _coordinator_is_live(resolved_state):
            m["status"] = "BLOCKED"
            m["reason"] = "COORDINATOR_NOT_RUNNING; use resume to recover the interrupted step"
            atomic_write_json(manifest_path, m)
        records = _checkpoint_records(run_dir)
        summary_path = run_dir / "summary.compact.json"
        if summary_path.is_file():
            try:
                data = read_json(summary_path)
            except Exception:
                data = {}
        else:
            data = {}
        data.update({
            "run_id": m["run_id"],
            "status": m["status"],
            "reason": m.get("reason", ""),
            "profile": m["profile"],
            "reproducible": m["reproducible"],
            "git_head": m["git_head"],
            **git_identity_fields(m),
            "done": len(records),
            "total": m["total_steps"],
            "cached": data.get("cached", 0),
            "ran": data.get("ran", 0),
            "reused": data.get("reused", 0),
            "selective": bool(m.get("selective")),
            "elapsed_s": data.get("elapsed_s", 0.0),
            "cpu_s": data.get("cpu_s", 0.0),
            "min_free_mib": data.get("min_free_mib"),
            "max_job_mib": data.get("max_job_mib"),
            "max_sup_mib": data.get("max_sup_mib"),
            "leftovers": data.get("leftovers", 0),
            "state_dir": str(resolved_state),
        })
        return data
    return {"status": "IDLE", "state_dir": str(resolved_state)}


def reset_state(state_dir: Path | None = None, *, keep_baseline: bool = False) -> dict[str, Any]:
    """Limpa o estado. Com `keep_baseline`, preserva somente a execucao `PASSED` de referencia (CI-RES-01-B)."""
    resolved_state = ensure_outside_repo(state_dir or default_state_dir())
    with StateLock(resolved_state):
        current_ptr = resolved_state / "current-run.json"
        removed_run = None
        if current_ptr.is_file():
            removed_run = read_json(current_ptr).get("run_id")
            current_ptr.unlink()
        runs_dir = resolved_state / "runs"
        baseline = ci_selective.find_baseline(resolved_state) if keep_baseline else None
        if runs_dir.is_dir():
            if baseline is None:
                shutil.rmtree(runs_dir)
            else:
                for child in runs_dir.iterdir():
                    if child.name != baseline.name:
                        shutil.rmtree(child) if child.is_dir() else child.unlink()
        if baseline is None:
            (resolved_state / "last-passed.json").unlink(missing_ok=True)
    return {
        "status": "RESET",
        "removed_run": removed_run if removed_run != (baseline.name if baseline else None) else None,
        "kept_baseline": baseline.name if baseline else None,
        "state_dir": str(resolved_state),
    }
