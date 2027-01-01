"""Invalidacao seletiva da CI local (CI-RES-01-B, LOTE051).

Uma execucao nova com `--selective` reaproveita uma etapa somente quando:

* a etapa tem politica explicita `reuse` em `POLICY_TABLE` (etapas sem mapeamento nunca sao reaproveitadas);
* a impressao digital dos insumos comprovados (comando normalizado, dominios do repositorio, fechamento de
  importacoes Python, arquivos citados nos argumentos, arvore `bin/Release`, estado dos grupos de artefatos
  lidos, ferramentas, dependencias, SDK, motor da CI e ambiente) e identica a da mesma etapa numa execucao
  anterior `PASSED`;
* o registro da execucao de referencia esta selado, aprovado e marcado como reaproveitavel;
* cada artefato reaproveitado existe no armazenamento imutavel de objetos, confere com o SHA-256 e, quando e
  SQLite (bancos e seeds), passa em `PRAGMA integrity_check`.

Qualquer insumo ausente, ilegivel, desconhecido ou dependencia nao comprovada torna a etapa nao reaproveitavel:
ela executa normalmente. `--reproducible` nunca reaproveita. Nada aqui grava no repositorio.
"""
from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import os
import platform
import shutil
import sqlite3
import sys
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

sys.dont_write_bytecode = True

TOOLS_DIR = Path(__file__).resolve().parent
GAME_ROOT = TOOLS_DIR.parent
REPO_ROOT = GAME_ROOT.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from toolkit.core.foundation import canonical, file_hash, load_json  # noqa: E402

# v2 (LOTE051, correcao): o motor segue so importacoes reais; registros guardam componentes e motivos.
SCHEMA = "rea.ci.selective/2"
ALWAYS = "always"
REUSE = "reuse"
NEVER = "never"
ALL_GROUPS = "*"

# Igual a ci_resume.IGNORED_TREE_DIRS (verificado nos autotestes).
IGNORED_TREE_DIRS = frozenset({"bin", "obj", ".venv", "artifacts", "__pycache__", ".godot", ".git"})
SQLITE_MAGIC = b"SQLite format 3\x00"
# Chamadas de carga dinamica reconhecidas na AST. Com nome literal, o modulo e rastreado; sem nome
# literal (ou exec/eval), a dependencia nao e comprovavel e o dominio `python` inteiro entra.
DYNAMIC_IMPORT_CALLS = ("import_module", "__import__", "run_module")
DYNAMIC_PATH_CALLS = ("run_path", "spec_from_file_location", "load_source", "SourceFileLoader")
DYNAMIC_CODE_CALLS = ("exec", "eval", "compile")
ENGINE_ENTRIES = (
    "game/tools/ci.py",
    "game/tools/ci_resume.py",
    "game/tools/ci_selective.py",
    "game/tools/contained.py",
)
ENV_KEYS = (
    "PATH", "PATHEXT", "PYTHONPATH", "PYTHONHOME", "LANG", "LC_ALL", "TZ",
    "REA_PYTHON", "REA_DOTNET", "REA_GODOT", "REA_PYDEPS",
    "DOTNET_ROOT", "DOTNET_CLI_TELEMETRY_OPTOUT", "DOTNET_NOLOGO", "TESTINGPLATFORM_TELEMETRY_OPTOUT",
    "DOTNET_SKIP_FIRST_TIME_EXPERIENCE", "DOTNET_GENERATE_ASPNET_CERTIFICATE", "DOTNET_CLI_USE_MSBUILD_SERVER",
    "MSBUILDDISABLENODEREUSE", "DOTNET_gcServer", "NUGET_PACKAGES",
)

# Dominios do repositorio (relativos a REPO_ROOT). Entradas com `*` sao padroes nao recursivos.
DOMAINS: dict[str, tuple[str, ...]] = {
    "build": (
        "game/src", "game/tests", "game/fixtures", "game/contracts", "game/simlab",
        "game/global.json", "game/Directory.Build.props", "game/Rea.slnx",
    ),
    "data": ("game/fixtures", "game/contracts", "game/simlab"),
    "client": ("game/client",),
    "client-data": ("game/client/*.json",),
    "python": ("game/tools", "toolkit"),
}


class Unprovable(Exception):
    """Um insumo ou dependencia nao pode ser comprovado: a etapa deve executar."""


@dataclass(frozen=True)
class StepPolicy:
    mode: str
    domains: tuple[str, ...] = ()
    build_tree: bool = False
    note: str = ""


POLICY_TABLE: tuple[tuple[str, StepPolicy], ...] = (
    ("sdk", StepPolicy(ALWAYS, note="a versao do SDK e insumo de todas as etapas")),
    ("restore", StepPolicy(ALWAYS, note="valida o cache local de pacotes a cada execucao")),
    ("vulnerabilities *", StepPolicy(ALWAYS, note="a base de vulnerabilidades e externa e muda com o tempo")),
    ("build", StepPolicy(REUSE, ("build",), note="reuso exige arvore bin/Release identica a aprovada")),
    ("tests", StepPolicy(REUSE, ("data",), True)),
    ("persistence-tests", StepPolicy(REUSE, ("data",), True)),
    ("simlab-tests", StepPolicy(REUSE, ("data",), True)),
    ("contained-tests", StepPolicy(ALWAYS, note="o autoteste de contencao depende do estado do host")),
    ("ci-resume-tests", StepPolicy(REUSE)),
    ("ci-selective-tests", StepPolicy(REUSE)),
    ("validator-tests", StepPolicy(REUSE, ("data", "client-data"))),
    ("headless-*", StepPolicy(REUSE, ("data",), True)),
    ("interruption", StepPolicy(REUSE, ("data", "client-data"), True)),
    # LOTE062-B: a conferência da observabilidade lê também os .gd do cliente (lista fechada contra bridge.gd e comandos) e as
    # fontes .cs de game/src (lista fechada contra o Core), que o dominio "build" declara; a árvore bin/Release não basta.
    ("obs-godot-check", StepPolicy(REUSE, ("build", "client"), True)),
    ("*-godot-check", StepPolicy(REUSE, ("data", "client-data"), True)),
    ("*-end-to-end", StepPolicy(REUSE, ("data", "client-data"), True)),
    ("godot-*", StepPolicy(REUSE, ("client", "data"), True)),
    ("independent-validation", StepPolicy(REUSE, ("data", "client-data"))),
    ("independent-simlab-validation", StepPolicy(REUSE, ("data",))),
    ("clean-restore", StepPolicy(NEVER, note="a verificacao de reprodutibilidade exige execucao integral")),
    ("clean-build", StepPolicy(NEVER, note="a verificacao de reprodutibilidade exige execucao integral")),
)


def policy_for(step_id: str) -> tuple[str | None, StepPolicy | None]:
    for pattern, policy in POLICY_TABLE:
        if fnmatch.fnmatchcase(step_id, pattern):
            return pattern, policy
    return None, None


def input_map_report() -> dict[str, Any]:
    """Mapa estatico e auditavel (usado por `ci.py --input-map`)."""
    return {
        "schema": SCHEMA,
        "domains": {name: list(entries) for name, entries in DOMAINS.items()},
        "engine": list(ENGINE_ENTRIES),
        "environment_keys": list(ENV_KEYS),
        "policies": [{"pattern": pattern, **asdict(policy)} for pattern, policy in POLICY_TABLE],
        "always_included": [
            "comando normalizado, cwd, codigo esperado, saidas declaradas e seeds",
            "fechamento de importacoes locais de cada script .py dos argumentos (dinamico => dominio python inteiro)",
            "conteudo de todo arquivo/pasta do repositorio citado nos argumentos",
            "conteudo dos grupos de artefatos citados (argumentos, saidas, seeds) antes da etapa",
            "motor da CI (fechamento de ENGINE_ENTRIES), ferramentas, dependencias, versao do SDK e ambiente",
        ],
        "never_reused": "etapas sem politica, ALWAYS, NEVER, --reproducible e registros com efeitos fora dos grupos",
    }


# --- hashing -----------------------------------------------------------------


def _hash_file(path: Path) -> str:
    try:
        return file_hash(path)
    except OSError as error:
        raise Unprovable(f"unreadable input: {path} ({error.__class__.__name__})") from error


def _raise(error: OSError) -> None:
    raise error


def _walk(root: Path) -> Iterable[Path]:
    try:
        for current, dirs, files in os.walk(root, onerror=_raise):
            dirs[:] = sorted(d for d in dirs if d not in IGNORED_TREE_DIRS)
            for name in sorted(files):
                yield Path(current) / name
    except OSError as error:
        raise Unprovable(f"unreadable directory: {root} ({error.__class__.__name__})") from error


def tree_content(root: Path, base: Path) -> dict[str, str]:
    """Mapa relativo->SHA-256 de uma arvore (vazio se ausente)."""
    if not root.exists():
        return {}
    if root.is_file():
        return {root.relative_to(base).as_posix(): _hash_file(root)}
    return {p.relative_to(base).as_posix(): _hash_file(p) for p in _walk(root)}


def stat_map(root: Path, base: Path) -> dict[str, tuple[int, int]]:
    result: dict[str, tuple[int, int]] = {}
    if not root.is_dir():
        return result
    for current, dirs, files in os.walk(root):
        dirs.sort()
        for name in files:
            full = Path(current) / name
            try:
                st = full.stat()
            except OSError:
                result[full.relative_to(base).as_posix()] = (-1, -1)
                continue
            result[full.relative_to(base).as_posix()] = (st.st_size, st.st_mtime_ns)
    return result


def repo_stat_signature(repo_root: Path) -> str:
    entries: list[list[Any]] = []
    for base_name in ("game", "toolkit"):
        base = repo_root / base_name
        if not base.is_dir():
            continue
        for current, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in IGNORED_TREE_DIRS)
            for name in sorted(files):
                full = Path(current) / name
                try:
                    st = full.stat()
                    entries.append([full.relative_to(repo_root).as_posix(), st.st_size, st.st_mtime_ns])
                except OSError:
                    entries.append([full.relative_to(repo_root).as_posix(), -1, -1])
    return hashlib.sha256(canonical(entries)).hexdigest()


def repo_content_digest(repo_root: Path) -> str:
    """Prova por conteudo (o `mtime` e so um filtro rapido): game/ e toolkit/ sem pastas ignoradas."""
    entries: dict[str, str] = {}
    for base_name in ("game", "toolkit"):
        base = repo_root / base_name
        if base.is_dir():
            entries.update(tree_content(base, repo_root))
    return digest(sorted(entries.items()))


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def build_tree_roots(game_root: Path) -> list[Path]:
    roots: list[Path] = []
    for folder in ("src", "tests"):
        parent = game_root / folder
        if not parent.is_dir():
            continue
        for project in sorted(p for p in parent.iterdir() if p.is_dir()):
            release = project / "bin" / "Release"
            if release.is_dir():
                roots.append(release)
    return roots


class BuildTree:
    """Hash da arvore bin/Release com cache por (tamanho, mtime_ns); `full()` ignora o cache."""

    def __init__(self, game_root: Path) -> None:
        self.game_root = game_root
        self._cache: dict[str, tuple[int, int, str]] = {}

    def _files(self) -> list[Path]:
        files: list[Path] = []
        for root in build_tree_roots(self.game_root):
            for current, dirs, names in os.walk(root, onerror=_raise):
                dirs.sort()
                files.extend(Path(current) / n for n in sorted(names))
        return files

    def signature(self) -> str:
        try:
            entries = []
            for p in self._files():
                st = p.stat()
                entries.append([p.relative_to(self.game_root).as_posix(), st.st_size, st.st_mtime_ns])
        except OSError as error:
            raise Unprovable(f"unreadable build tree ({error.__class__.__name__})") from error
        return digest(entries)

    def hash(self, *, use_cache: bool = True) -> str:
        try:
            files = self._files()
        except OSError as error:
            raise Unprovable(f"unreadable build tree ({error.__class__.__name__})") from error
        if not files:
            raise Unprovable("build tree is empty")
        entries = []
        for p in files:
            rel = p.relative_to(self.game_root).as_posix()
            try:
                st = p.stat()
            except OSError as error:
                raise Unprovable(f"unreadable build output: {p}") from error
            cached = self._cache.get(rel)
            if use_cache and cached and cached[0] == st.st_size and cached[1] == st.st_mtime_ns:
                sha = cached[2]
            else:
                sha = _hash_file(p)
                self._cache[rel] = (st.st_size, st.st_mtime_ns, sha)
            entries.append([rel, sha])
        return digest(entries)

    def forget(self) -> None:
        self._cache.clear()


# --- dominios e fechamento Python ---------------------------------------------


def domain_content(name: str, repo_root: Path) -> dict[str, str]:
    if name not in DOMAINS:
        raise Unprovable(f"unknown input domain: {name}")
    result: dict[str, str] = {}
    for entry in DOMAINS[name]:
        if "*" in entry:
            parent = repo_root / Path(entry).parent
            if not parent.is_dir():
                raise Unprovable(f"missing input domain entry: {entry}")
            for p in sorted(parent.iterdir()):
                if p.is_file() and fnmatch.fnmatchcase(p.name, Path(entry).name):
                    result[p.relative_to(repo_root).as_posix()] = _hash_file(p)
            continue
        path = repo_root / entry
        if path.is_file():
            result[path.relative_to(repo_root).as_posix()] = _hash_file(path)
        elif path.is_dir():
            result.update(tree_content(path, repo_root))
        else:
            raise Unprovable(f"missing input domain entry: {entry}")
    return result


def _module_candidates(module: str, search: Iterable[Path], repo_root: Path) -> list[Path]:
    parts = module.split(".")
    found: list[Path] = []
    for root in search:
        target = root.joinpath(*parts)
        module_file = target.with_suffix(".py")
        package_init = target / "__init__.py"
        hit = module_file if module_file.is_file() else package_init if package_init.is_file() else None
        if hit is None:
            continue
        found.append(hit)
        # pacotes intermediarios tambem executam ao importar
        for depth in range(1, len(parts)):
            init = root.joinpath(*parts[:depth]) / "__init__.py"
            if init.is_file():
                found.append(init)
        break
    return [p for p in found if _inside(p, repo_root)]


def _inside(child: Path, parent: Path) -> bool:
    try:
        Path(os.path.abspath(child)).relative_to(Path(os.path.abspath(parent)))
        return True
    except ValueError:
        return False


def _call_name(node: ast.Call) -> tuple[str | None, bool]:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id, True
    if isinstance(func, ast.Attribute):
        return func.attr, False
    return None, False


def _literal_arg(node: ast.Call, index: int) -> str | None:
    if len(node.args) > index and isinstance(node.args[index], ast.Constant) and isinstance(node.args[index].value, str):
        return node.args[index].value
    return None


def python_closure(
    entry: Path,
    repo_root: Path,
    tools_dir: Path,
    *,
    follow_script_literals: bool = True,
) -> tuple[dict[str, str], bool]:
    """Arquivos locais importados transitivamente; True se ha carga dinamica nao resolvivel.

    `follow_script_literals` tambem segue textos `<nome>.py` existentes em `tools/` (scripts de etapa que
    chamam outros scripts por subprocesso). O motor da CI usa False: ele so cita os scripts das etapas.
    """
    queue = [Path(os.path.abspath(entry))]
    seen: dict[str, str] = {}
    dynamic = False
    while queue:
        current = queue.pop()
        rel = current.relative_to(repo_root).as_posix()
        if rel in seen:
            continue
        if not current.is_file():
            raise Unprovable(f"missing python input: {rel}")
        seen[rel] = _hash_file(current)
        try:
            source = current.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(current))
        except (OSError, UnicodeDecodeError, SyntaxError) as error:
            raise Unprovable(f"cannot analyse python input: {rel} ({error.__class__.__name__})") from error
        search = (current.parent, tools_dir, repo_root)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name, bare = _call_name(node)
                if name in DYNAMIC_IMPORT_CALLS:
                    module = _literal_arg(node, 0)
                    if module is None or module.startswith("."):
                        dynamic = True
                    else:
                        queue.extend(_module_candidates(module, search, repo_root))
                elif name in DYNAMIC_PATH_CALLS:
                    target = _literal_arg(node, 1 if name == "spec_from_file_location" else 0)
                    candidate = (current.parent / target) if target else None
                    if candidate is not None and candidate.suffix == ".py" and candidate.is_file() and _inside(candidate, repo_root):
                        queue.append(candidate)
                    else:
                        dynamic = True
                elif bare and name in DYNAMIC_CODE_CALLS:
                    dynamic = True
            if isinstance(node, ast.Import):
                for alias in node.names:
                    queue.extend(_module_candidates(alias.name, search, repo_root))
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    base = current.parent
                    for _ in range(node.level - 1):
                        base = base.parent
                    roots: tuple[Path, ...] = (base,)
                    module = node.module or ""
                else:
                    roots = search
                    module = node.module or ""
                if module:
                    queue.extend(_module_candidates(module, roots, repo_root))
                for alias in node.names:
                    name = f"{module}.{alias.name}" if module else alias.name
                    queue.extend(_module_candidates(name, roots, repo_root))
            elif follow_script_literals and isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith(".py"):
                candidate = tools_dir / Path(node.value).name
                if candidate.is_file():
                    queue.append(candidate)
    return seen, dynamic


# --- registros selados ---------------------------------------------------------


def seal(record: dict[str, Any]) -> dict[str, Any]:
    body = {k: v for k, v in record.items() if k != "record_sha256"}
    record["record_sha256"] = digest(body)
    return record


def seal_ok(record: dict[str, Any]) -> bool:
    expected = record.get("record_sha256")
    if not isinstance(expected, str):
        return False
    body = {k: v for k, v in record.items() if k != "record_sha256"}
    return digest(body) == expected


# --- armazenamento de objetos ------------------------------------------------------


def object_path(run_dir: Path, sha: str) -> Path:
    return run_dir / "objects" / sha[:2] / sha


def _atomic_copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
    try:
        shutil.copyfile(source, tmp)
        with tmp.open("rb+") as stream:
            os.fsync(stream.fileno())
        os.replace(tmp, destination)
    finally:
        if tmp.exists():
            tmp.unlink()


def store_object(run_dir: Path, source: Path, sha: str) -> None:
    target = object_path(run_dir, sha)
    if target.is_file() and file_hash(target) == sha:
        return
    _atomic_copy(source, target)
    if file_hash(target) != sha:
        target.unlink(missing_ok=True)
        raise OSError(f"object store verification failed for {source}")


def import_object(run_dir: Path, source_run: Path, sha: str) -> None:
    """Traz um objeto verificado da execucao de referencia (link fisico quando possivel)."""
    source = object_path(source_run, sha)
    target = object_path(run_dir, sha)
    if target.is_file() and file_hash(target) == sha:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        tmp = target.with_name(f".{target.name}.{uuid.uuid4().hex}.lnk")
        os.link(source, tmp)
        os.replace(tmp, target)
    except OSError:
        _atomic_copy(source, target)
    if file_hash(target) != sha:
        target.unlink(missing_ok=True)
        raise Unprovable(f"imported object does not match its digest: {sha}")


def sqlite_problem(path: Path) -> str | None:
    """None se nao for SQLite ou se `integrity_check` for ok; caso contrario, a descricao."""
    try:
        with path.open("rb") as stream:
            header = stream.read(len(SQLITE_MAGIC))
    except OSError as error:
        return f"unreadable ({error.__class__.__name__})"
    if header != SQLITE_MAGIC:
        return None
    uri = Path(os.path.abspath(path)).as_uri() + "?mode=ro&immutable=1"
    try:
        connection = sqlite3.connect(uri, uri=True)
        try:
            rows = connection.execute("PRAGMA integrity_check").fetchall()
        finally:
            connection.close()
    except sqlite3.Error as error:
        return f"sqlite error: {error}"
    if rows != [("ok",)]:
        return f"integrity_check: {rows[:3]}"
    return None


def verify_object(run_dir: Path, sha: str) -> str | None:
    path = object_path(run_dir, sha)
    if not path.is_file():
        return "missing object"
    try:
        if file_hash(path) != sha:
            return "digest mismatch"
    except OSError as error:
        return f"unreadable object ({error.__class__.__name__})"
    return sqlite_problem(path)


# --- contexto por execucao ---------------------------------------------------------


@dataclass
class Observation:
    pattern: str | None
    policy: StepPolicy | None
    groups: frozenset[str]
    fingerprint: str | None = None
    reason: str = ""
    inputs: dict[str, Any] = field(default_factory=dict)
    pre_groups: dict[str, str] = field(default_factory=dict)
    pre_stat: dict[str, tuple[int, int]] = field(default_factory=dict)
    pre_build_sig: str | None = None
    pre_build_hash: str | None = None
    pre_repo_sig: str | None = None
    pre_repo_content: str | None = None
    # digest por componente da impressao digital (comparavel entre execucoes) e motivo da recusa de reuso
    components: dict[str, str] = field(default_factory=dict)
    reuse_rejection: str = ""
    changed_components: list[str] = field(default_factory=list)

    @property
    def reusable_policy(self) -> bool:
        return self.policy is not None and self.policy.mode == REUSE


class SelectiveContext:
    def __init__(
        self,
        *,
        run_dir: Path,
        artifacts_dir: Path,
        repro_dir: Path,
        repo_root: Path,
        game_root: Path,
        tools: dict[str, str | None],
        tools_fp: dict[str, Any],
        deps_fp: str,
        godot_enabled: bool,
        profile_repr: str,
        enabled: bool,
        baseline_dir: Path | None,
    ) -> None:
        self.run_dir = run_dir
        self.artifacts_dir = artifacts_dir
        self.repro_dir = repro_dir
        self.repo_root = repo_root
        self.game_root = game_root
        self.tools_dir = game_root / "tools"
        self.tools = tools
        self.tools_fp = tools_fp
        self.deps_fp = deps_fp
        self.godot_enabled = godot_enabled
        self.profile_repr = profile_repr
        self.enabled = enabled
        self.baseline_dir = baseline_dir
        self.build_tree = BuildTree(game_root)
        self._domains: dict[str, str] = {}
        self._files: dict[str, str] = {}
        self._closures: dict[str, tuple[dict[str, str], bool]] = {}
        self._engine: tuple[str, dict[str, str]] | None = None
        self._baseline_records: dict[str, dict[str, Any]] | None = None
        self._repo_sig = repo_stat_signature(repo_root)
        self._repo_content = repo_content_digest(repo_root)

    # caches dependem de o repositorio nao mudar durante a execucao
    def _check_repo_unchanged(self) -> None:
        current = repo_stat_signature(self.repo_root)
        if current == self._repo_sig:
            return
        self._repo_sig = current
        content = repo_content_digest(self.repo_root)
        if content != self._repo_content:
            self._domains.clear()
            self._files.clear()
            self._closures.clear()
            self._engine = None
            self._repo_content = content

    def domain_hash(self, name: str) -> str:
        if name not in self._domains:
            self._domains[name] = digest(sorted(domain_content(name, self.repo_root).items()))
        return self._domains[name]

    def file_digest(self, path: Path) -> str:
        rel = path.relative_to(self.repo_root).as_posix()
        if rel not in self._files:
            if path.is_dir():
                self._files[rel] = digest(sorted(tree_content(path, self.repo_root).items()))
            elif path.is_file():
                self._files[rel] = _hash_file(path)
            else:
                raise Unprovable(f"missing input: {rel}")
        return self._files[rel]

    def closure(self, path: Path) -> tuple[dict[str, str], bool]:
        key = path.relative_to(self.repo_root).as_posix()
        if key not in self._closures:
            self._closures[key] = python_closure(path, self.repo_root, self.tools_dir)
        return self._closures[key]

    def engine_components(self) -> tuple[str, dict[str, str]]:
        """Motor da CI: fechamento por importacoes reais (inclusive dinamicas com nome literal).

        Os textos `<nome>.py` do motor sao os scripts das etapas, ja rastreados por etapa; nao entram aqui.
        Carga dinamica nao resolvivel no motor inclui o dominio `python` inteiro (invalidacao conservadora).
        """
        if self._engine is None:
            files: dict[str, str] = {}
            dynamic = False
            for entry in ENGINE_ENTRIES:
                closure, is_dynamic = python_closure(
                    self.repo_root / entry, self.repo_root, self.tools_dir, follow_script_literals=False
                )
                files.update(closure)
                dynamic = dynamic or is_dynamic
            components = {f"engine:{rel}": sha for rel, sha in sorted(files.items())}
            if dynamic:
                components["engine:domain:python"] = self.domain_hash("python")
            self._engine = (digest(sorted(components.items())), components)
        return self._engine

    def engine_hash(self) -> str:
        return self.engine_components()[0]

    def environment(self) -> dict[str, Any]:
        return {
            "platform": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "python": sys.version,
            "profile": "economic",
            "profile_limits": self.profile_repr,
            "godot_enabled": self.godot_enabled,
            "env": {key: os.environ.get(key) for key in ENV_KEYS},
        }

    # --- classificacao de caminhos ---

    def _tokens(self) -> list[tuple[str, str]]:
        pairs = [
            (str(self.artifacts_dir), "<ART>"),
            (str(self.repro_dir), "<REPRO>"),
            (str(self.game_root), "<GAME>"),
            (str(self.repo_root), "<REPO>"),
        ]
        for name in ("python", "dotnet", "godot"):
            value = self.tools.get(name)
            if value:
                pairs.append((str(value), f"<{name}>"))
        return sorted(pairs, key=lambda item: len(item[0]), reverse=True)

    def normalize(self, value: Any) -> str:
        text = str(value)
        for raw, token in self._tokens():
            if text == raw or text.startswith(raw + os.sep) or text.startswith(raw + "/"):
                return token + text[len(raw):].replace("\\", "/")
        return text

    @staticmethod
    def _looks_like_path(value: Any) -> bool:
        if isinstance(value, Path):
            return True
        text = str(value)
        if text.startswith("-") or "://" in text:
            return False
        return "/" in text or "\\" in text

    def _group_of(self, path: Path) -> str:
        rel = Path(os.path.abspath(path)).relative_to(Path(os.path.abspath(self.artifacts_dir)))
        return rel.parts[0] if rel.parts else ALL_GROUPS

    def _is_tool(self, path: Path) -> bool:
        absolute = os.path.normcase(os.path.abspath(path))
        return any(v and os.path.normcase(os.path.abspath(v)) == absolute for v in self.tools.values())

    # --- observacao ---

    def _groups_for(self, spec: Any) -> set[str]:
        groups: set[str] = set()
        for path in (*spec.declared_outputs, *spec.seeded_inputs, *(p for pair in spec.seed_sources for p in pair)):
            if _inside(path, self.artifacts_dir):
                groups.add(self._group_of(path))
        return groups

    def _group_contents(self, groups: frozenset[str]) -> dict[str, str]:
        if ALL_GROUPS in groups:
            return tree_content(self.artifacts_dir, self.artifacts_dir)
        merged: dict[str, str] = {}
        for name in sorted(groups):
            merged.update(tree_content(self.artifacts_dir / name, self.artifacts_dir))
        return merged

    def begin_step(self, spec: Any, sdk_version: str) -> Observation:
        pattern, policy = policy_for(spec.step_id)
        obs = Observation(pattern=pattern, policy=policy, groups=frozenset())
        if policy is None:
            obs.reason = "UNMAPPED: step has no explicit input policy"
            return obs
        if policy.mode != REUSE:
            obs.reason = f"{policy.mode.upper()}: {policy.note}"
            return obs
        try:
            self._check_repo_unchanged()
            obs.groups = frozenset(self._groups_for(spec))
            args = spec.args_fn()
            normalized_args: list[str] = []
            files: dict[str, str] = {}
            uses_build_tree = False
            groups = set(obs.groups)
            dynamic = False
            for arg in args:
                normalized_args.append(self.normalize(arg))
                if not self._looks_like_path(arg):
                    continue
                path = Path(str(arg))
                if not path.is_absolute():
                    path = Path(spec.cwd) / path
                path = Path(os.path.abspath(path))
                if self._is_tool(path):
                    continue
                if _inside(path, self.artifacts_dir):
                    groups.add(self._group_of(path))
                    continue
                if _inside(path, self.repo_root):
                    rel_parts = path.relative_to(self.repo_root).parts
                    if any(part in IGNORED_TREE_DIRS for part in rel_parts):
                        if not policy.build_tree:
                            raise Unprovable(f"step reads build output without build_tree policy: {self.normalize(path)}")
                        uses_build_tree = True
                        continue
                    files[path.relative_to(self.repo_root).as_posix()] = self.file_digest(path)
                    if path.suffix == ".py":
                        closure, is_dynamic = self.closure(path)
                        files.update(closure)
                        dynamic = dynamic or is_dynamic
                    continue
                raise Unprovable(f"argument outside repository and artifacts: {self.normalize(path)}")
            domains = set(policy.domains)
            if dynamic:
                domains.add("python")
            obs.groups = frozenset(groups)
            obs.pre_stat = stat_map(self.artifacts_dir, self.artifacts_dir)
            obs.pre_groups = self._group_contents(obs.groups)
            if build_tree_roots(self.game_root):
                obs.pre_build_sig = self.build_tree.signature()
                obs.pre_build_hash = self.build_tree.hash()
            obs.pre_repo_sig = self._repo_sig
            obs.pre_repo_content = self._repo_content
            if not sdk_version:
                raise Unprovable("SDK version unknown")
            build_tree_hash = self.build_tree.hash() if (policy.build_tree or uses_build_tree) else None
            if (policy.build_tree or uses_build_tree) and build_tree_hash is None:
                raise Unprovable("build tree unavailable")
            obs.inputs = {
                "domains": sorted(domains),
                "files": sorted(files),
                "groups": sorted(obs.groups),
                "build_tree": build_tree_hash is not None,
                "dynamic_python": dynamic,
            }
            material = {
                "schema": SCHEMA,
                "step_id": spec.step_id,
                "policy": asdict(policy),
                "args": normalized_args,
                "cwd": self.normalize(spec.cwd),
                "expected": spec.expected,
                "declared_outputs": [self.normalize(p) for p in spec.declared_outputs],
                "seeded_inputs": [self.normalize(p) for p in spec.seeded_inputs],
                "seed_sources": [[self.normalize(a), self.normalize(b)] for a, b in spec.seed_sources],
                "engine": self.engine_hash(),
                "tools": self.tools_fp,
                "deps": self.deps_fp,
                "sdk": sdk_version,
                "environment": self.environment(),
                "domains": {name: self.domain_hash(name) for name in sorted(domains)},
                "files": dict(sorted(files.items())),
                "build_tree": build_tree_hash,
                "groups": digest(sorted(obs.pre_groups.items())),
                "group_names": sorted(obs.groups),
            }
            obs.fingerprint = digest(material)
            components = {key: digest(value) for key, value in material.items() if key not in ("files", "domains")}
            components.update({f"file:{rel}": sha for rel, sha in files.items()})
            components.update({f"domain:{name}": value for name, value in material["domains"].items()})
            components.update(self.engine_components()[1])
            obs.components = dict(sorted(components.items()))
        except Exception as error:  # noqa: BLE001 - qualquer falha de prova invalida o reuso, nunca a CI
            obs.fingerprint = None
            kind = "UNPROVEN" if isinstance(error, Unprovable) else f"UNPROVEN ({error.__class__.__name__})"
            obs.reason = f"{kind}: {error}"
            if not obs.pre_stat:
                try:
                    obs.pre_stat = stat_map(self.artifacts_dir, self.artifacts_dir)
                except OSError:
                    obs.pre_stat = {}
        return obs

    # --- referencia ---

    def baseline_records(self) -> dict[str, dict[str, Any]]:
        if self._baseline_records is not None:
            return self._baseline_records
        records: dict[str, dict[str, Any]] = {}
        duplicates: set[str] = set()
        if self.baseline_dir is not None:
            for path in sorted((self.baseline_dir / "checkpoints").glob("*.json")):
                try:
                    record = load_json(path.read_text(encoding="utf-8"))
                except Exception:
                    continue
                if not isinstance(record, dict):
                    continue
                step_id = record.get("step_id")
                if step_id in records:
                    duplicates.add(step_id)
                records[step_id] = record
        for step_id in duplicates:
            records.pop(step_id, None)
        self._baseline_records = records
        return records

    def plan_reuse(self, spec: Any, obs: Observation) -> tuple[dict[str, Any] | None, str]:
        """Devolve (registro preparado, motivo). O registro so existe quando todo o reuso foi comprovado.

        O motivo de recusa fica em `obs.reuse_rejection` e chega ao registro final da etapa executada.
        """
        record, reason = self._plan_reuse(spec, obs)
        if record is None:
            obs.reuse_rejection = reason
        return record, reason

    def _plan_reuse(self, spec: Any, obs: Observation) -> tuple[dict[str, Any] | None, str]:
        if not self.enabled:
            return None, "selective reuse disabled for this run"
        if self.baseline_dir is None:
            return None, "no approved baseline run"
        if not obs.reusable_policy:
            return None, obs.reason
        if obs.fingerprint is None:
            return None, obs.reason
        base = self.baseline_records().get(spec.step_id)
        if base is None:
            return None, "baseline has no unique record for this step"
        if not seal_ok(base):
            return None, "baseline record seal is missing or invalid"
        sel = base.get("selective") or {}
        if base.get("skipped") or not base.get("approved") or not sel.get("reusable"):
            return None, "baseline record is not approved and reusable"
        if sel.get("schema") != SCHEMA:
            return None, "baseline record schema differs"
        if base.get("exit") != spec.expected:
            return None, "baseline exit code differs from expected"
        if sel.get("fingerprint") != obs.fingerprint:
            before: dict[str, str] = sel.get("components") or {}
            changed = sorted(k for k in set(before) | set(obs.components) if before.get(k) != obs.components.get(k))
            obs.changed_components = changed[:200]
            shown = ", ".join(changed[:8]) + (f" (+{len(changed) - 8})" if len(changed) > 8 else "")
            return None, f"inputs changed since baseline: {shown or 'components not recorded'}"
        outputs: dict[str, str] = sel.get("observed_outputs") or {}
        deleted: list[str] = sel.get("deleted_outputs") or []
        logs: dict[str, str] = sel.get("log_objects") or {}
        if set(logs) != {"stdout", "stderr"}:
            return None, "baseline logs are not stored"
        for rel in list(outputs) + list(deleted):
            target = Path(os.path.abspath(self.artifacts_dir / rel))
            if not _inside(target, self.artifacts_dir) or ".." in Path(rel).parts:
                return None, f"baseline output outside artifacts: {rel}"
            if ALL_GROUPS not in obs.groups and Path(rel).parts[0] not in obs.groups:
                return None, f"baseline output outside the step groups: {rel}"
        for sha in [*outputs.values(), *logs.values()]:
            problem = verify_object(self.baseline_dir, sha)
            if problem:
                return None, f"baseline artifact invalid ({problem}): {sha[:12]}"
        if spec.step_id == "build":
            try:
                current = self.build_tree.hash(use_cache=False)
            except Unprovable as error:
                return None, f"build tree unprovable: {error}"
            if current != sel.get("post_build_tree"):
                return None, "build tree differs from the approved build"
        present_after = (set(obs.pre_stat) - set(deleted)) | set(outputs)
        for path in spec.declared_outputs:
            if _inside(path, self.artifacts_dir):
                rel = Path(os.path.abspath(path)).relative_to(Path(os.path.abspath(self.artifacts_dir))).as_posix()
                if rel not in present_after:
                    return None, f"declared output not reproduced by baseline: {rel}"
        record = {
            "step_index": spec.index,
            "step_id": spec.step_id,
            "exit": base.get("exit"),
            "measures": {},
            "baseline_measures": base.get("measures", {}),
            "reused": True,
            "reused_from": {"run_id": self.baseline_dir.name, "record_sha256": base.get("record_sha256")},
            "approved": True,
            "selective": {
                "schema": SCHEMA,
                "decision": "REUSED",
                "reason": "fingerprint, seal and artifacts verified",
                "policy": obs.pattern,
                "fingerprint": obs.fingerprint,
                "components": obs.components,
                "inputs": obs.inputs,
                "reusable": True,
                "observed_outputs": dict(outputs),
                "deleted_outputs": list(deleted),
                "log_objects": dict(logs),
                "post_build_tree": sel.get("post_build_tree"),
            },
        }
        return record, "fingerprint, seal and artifacts verified"

    def stage(self, record: dict[str, Any]) -> None:
        sel = record["selective"]
        assert self.baseline_dir is not None
        for sha in [*sel["observed_outputs"].values(), *sel["log_objects"].values()]:
            import_object(self.run_dir, self.baseline_dir, sha)

    def apply(self, spec: Any, record: dict[str, Any], logs_dir: Path) -> dict[str, Any]:
        """Aplica um reuso preparado a partir do proprio armazenamento (idempotente; usado tambem na retomada)."""
        sel = record["selective"]
        for sha in [*sel["observed_outputs"].values(), *sel["log_objects"].values()]:
            problem = verify_object(self.run_dir, sha)
            if problem:
                raise Unprovable(f"staged object invalid ({problem}): {sha[:12]}")
        for rel, sha in sorted(sel["observed_outputs"].items()):
            target = self.artifacts_dir / rel
            for suffix in ("-wal", "-shm", "-journal"):
                sidecar = Path(str(target) + suffix)
                if sidecar.is_file() and Path(str(rel) + suffix).as_posix() not in sel["observed_outputs"]:
                    sidecar.unlink()
            _atomic_copy(object_path(self.run_dir, sha), target)
            if file_hash(target) != sha:
                raise Unprovable(f"reused artifact mismatch after copy: {rel}")
        for rel in sel["deleted_outputs"]:
            (self.artifacts_dir / rel).unlink(missing_ok=True)
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in spec.step_id)
        out_log = logs_dir / f"{spec.index:03d}-{safe}.out"
        err_log = logs_dir / f"{spec.index:03d}-{safe}.err"
        _atomic_copy(object_path(self.run_dir, sel["log_objects"]["stdout"]), out_log)
        _atomic_copy(object_path(self.run_dir, sel["log_objects"]["stderr"]), err_log)
        digests: dict[str, str] = {}
        for path in spec.declared_outputs:
            if not path.is_file():
                raise Unprovable(f"declared output missing after reuse: {path}")
            digests[str(path)] = file_hash(path)
        record["output_digests"] = digests
        record["stdout_log"] = str(out_log)
        record["stderr_log"] = str(err_log)
        return record

    # --- registro de etapas executadas ---

    def finish_executed(self, spec: Any, obs: Observation, record: dict[str, Any], out_log: Path, err_log: Path) -> None:
        record["approved"] = True
        sel: dict[str, Any] = {
            "schema": SCHEMA,
            "decision": "RAN",
            "policy": obs.pattern,
            "fingerprint": obs.fingerprint,
            "components": obs.components,
            "inputs": obs.inputs,
            "reusable": False,
            "reason": obs.reason,
            # por que nao houve reuso (preservado; `reason` descreve o armazenamento para o proximo reuso)
            "reuse_rejection": obs.reuse_rejection or obs.reason,
            "changed_components": obs.changed_components,
        }
        record["selective"] = sel
        if not obs.reusable_policy or obs.fingerprint is None:
            return
        try:
            post_stat = stat_map(self.artifacts_dir, self.artifacts_dir)
            changed = {rel for rel in set(post_stat) | set(obs.pre_stat) if post_stat.get(rel) != obs.pre_stat.get(rel)}
            if ALL_GROUPS not in obs.groups:
                outside = sorted(rel for rel in changed if Path(rel).parts[0] not in obs.groups)
                if outside:
                    sel["reason"] = f"side effects outside declared groups: {outside[:3]}"
                    return
            if spec.step_id != "build" and obs.pre_build_sig is not None and self.build_tree.signature() != obs.pre_build_sig:
                self.build_tree.forget()
                if self.build_tree.hash(use_cache=False) != obs.pre_build_hash:
                    sel["reason"] = "step modified the build tree"
                    return
            if repo_stat_signature(self.repo_root) != obs.pre_repo_sig and repo_content_digest(self.repo_root) != obs.pre_repo_content:
                sel["reason"] = "repository changed while the step ran"
                return
            post_groups = self._group_contents(obs.groups)
            outputs = {rel: sha for rel, sha in post_groups.items() if obs.pre_groups.get(rel) != sha}
            deleted = sorted(rel for rel in obs.pre_groups if rel not in post_groups)
            for rel, sha in sorted(outputs.items()):
                store_object(self.run_dir, self.artifacts_dir / rel, sha)
            logs = {}
            for name, path in (("stdout", out_log), ("stderr", err_log)):
                sha = file_hash(path)
                store_object(self.run_dir, path, sha)
                logs[name] = sha
            if spec.step_id == "build":
                self.build_tree.forget()
                sel["post_build_tree"] = self.build_tree.hash(use_cache=False)
            sel.update({
                "observed_outputs": outputs,
                "deleted_outputs": deleted,
                "log_objects": logs,
                "reusable": True,
                "reason": "approved and stored for future reuse",
            })
        except (OSError, Unprovable) as error:
            sel["reusable"] = False
            sel["reason"] = f"not stored for reuse: {error}"
        finally:
            if spec.step_id == "build":
                self.build_tree.forget()


def find_baseline(state_dir: Path, current_run: str | None = None) -> Path | None:
    pointer = state_dir / "last-passed.json"
    if not pointer.is_file():
        return None
    try:
        data = load_json(pointer.read_text(encoding="utf-8"))
        run_id = data["run_id"]
    except Exception:
        return None
    if not isinstance(run_id, str) or run_id == current_run or "/" in run_id or "\\" in run_id:
        return None
    run_dir = state_dir / "runs" / run_id
    manifest = run_dir / "manifest.json"
    try:
        m = load_json(manifest.read_text(encoding="utf-8"))
    except Exception:
        return None
    if m.get("status") != "PASSED" or m.get("selective_schema") != SCHEMA:
        return None
    return run_dir


def mark_passed(state_dir: Path, run_id: str, write_json: Any) -> None:
    write_json(state_dir / "last-passed.json", {"run_id": run_id, "selective_schema": SCHEMA})


def dumps(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True)
