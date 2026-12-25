"""Integração contínua local retomável (CI-RES-01-A) com invalidação seletiva opcional (CI-RES-01-B).

Uso legado: python -B game/tools/ci.py [--reproducible]
Uso retomável: python -B game/tools/ci.py --start|--resume|--pause|--status|--reset [--reproducible] [--compact]
Uso seletivo: python -B game/tools/ci.py --start --selective [--compact]  (incompatível com --reproducible)
Mapa de insumos: python -B game/tools/ci.py --input-map
"""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ci_resume  # noqa: E402
import contained  # noqa: E402


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Local reproducible and resumable CI")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--start", action="store_true", help="Start a new CI run")
    group.add_argument("--resume", action="store_true", help="Resume the current paused/interrupted CI run")
    group.add_argument("--pause", action="store_true", help="Request cooperative pause after the current step")
    group.add_argument("--pause-immediate", action="store_true", help="Request immediate pause")
    group.add_argument("--status", action="store_true", help="Show current CI run status")
    group.add_argument("--reset", action="store_true", help="Clear stored CI state outside repository")
    group.add_argument("--input-map", action="store_true", help="Print the explicit selective-invalidation input map")
    parser.add_argument("--reproducible", action="store_true", help="Run clean-restore and clean-build reproducibility check")
    parser.add_argument("--selective", action="store_true", help="Reuse proven steps of the last PASSED run (not with --reproducible)")
    parser.add_argument("--keep-baseline", action="store_true", help="With --reset, keep the approved PASSED baseline run")
    parser.add_argument("--compact", action="store_true", help="Emit compact console output")
    parser.add_argument("--json", action="store_true", help="Emit JSON for status/pause/reset")
    parser.add_argument("--state-dir", type=Path, default=None, help="External CI state directory")
    parser.add_argument("--memory-wait-seconds", type=int, default=60, help="Seconds to wait for >=2048 MiB before pausing")
    return parser.parse_args(argv)


def main(argv=None):
    sys.stdout.reconfigure(errors="backslashreplace")
    args = parse_args(sys.argv[1:] if argv is None else argv)

    if args.status:
        info = ci_resume.query_status(args.state_dir)
        print(json.dumps(info, indent=2, ensure_ascii=False) if args.json else ci_resume._format_compact_line(info) if "done" in info else f"CI {info['status']} state_dir={info['state_dir']}")
        return 0
    if args.pause or args.pause_immediate:
        info = ci_resume.request_pause(args.state_dir, immediate=args.pause_immediate)
        print(json.dumps(info, indent=2, ensure_ascii=False) if args.json else f"PAUSE_REQUESTED run={info['run_id']} action={info['action']}")
        return 0
    if args.reset:
        info = ci_resume.reset_state(args.state_dir, keep_baseline=args.keep_baseline)
        print(json.dumps(info, indent=2, ensure_ascii=False) if args.json else f"RESET state_dir={info['state_dir']} removed={info['removed_run']}")
        return 0
    if args.input_map:
        print(json.dumps(ci_resume.ci_selective.input_map_report(), indent=2, ensure_ascii=False))
        return 0
    if args.selective and not args.start:
        # A retomada herda o modo do manifesto; a chamada legada continua integral.
        print("BLOCKED: --selective requires --start (resume keeps the mode recorded in the run manifest)")
        return ci_resume.EXIT_BLOCKED

    mode = "resume" if args.resume else "start"
    if not args.start and not args.resume:
        # Chamada direta legada (`python -B game/tools/ci.py [--reproducible]`): sempre inicia limpa se IDLE/PASSED.
        status_info = ci_resume.query_status(args.state_dir)
        if status_info.get("status") in ("PASSED", "RESET"):
            ci_resume.reset_state(args.state_dir)

    code, _ = ci_resume.run_ci(
        mode=mode,
        reproducible=args.reproducible,
        state_dir=args.state_dir,
        compact_output=args.compact,
        memory_wait_seconds=args.memory_wait_seconds,
        selective=args.selective,
    )
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except contained.Blocked as blocked:
        print(contained.describe(blocked))
        sys.exit(ci_resume.EXIT_BLOCKED)
