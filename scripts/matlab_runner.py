#!/usr/bin/env python3
"""Run MATLAB batch commands with persisted environment detection and logs."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import matlab_env  # noqa: E402

ENV_FAILURE_MARKERS = [
    "No such file or directory",
    "The system cannot find the file specified",
    "failed to start MATLAB",
    "License checkout failed",
    "MATLAB is not activated",
    "Invalid MEX-file",
]


def configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def matlab_quote(value: str) -> str:
    return value.replace("'", "''")


def build_batch(project_root: Path, entry: str | None, command: str | None, checkcode: bool) -> str:
    root = matlab_quote(str(project_root.resolve()))
    parts = [
        "try",
        f"cd('{root}');",
        f"addpath(genpath('{root}'));",
    ]
    if checkcode:
        parts.append("disp('=== checkcode ===');")
        parts.append("files = dir(fullfile(pwd, '**', '*.m'));")
        parts.append("for k = 1:numel(files), checkcode(fullfile(files(k).folder, files(k).name)); end;")
    if command:
        parts.append(command)
    elif entry:
        entry_path = matlab_quote(entry.replace("\\", "/"))
        parts.append(f"run('{entry_path}');")
    else:
        parts.append("disp('No entry or command provided. MATLAB environment is ready.');")
    parts.extend([
        "catch ME",
        "disp(getReport(ME, 'extended'));",
        "exit(1);",
        "end;",
        "exit(0);",
    ])
    return " ".join(parts)


def run_once(matlab_exe: Path, batch: str, log_path: Path, timeout: int) -> subprocess.CompletedProcess[str] | None:
    command = [str(matlab_exe), "-batch", batch]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            timeout=timeout,
        )
    except OSError as exc:
        log_path.write_text(f"Failed to start MATLAB: {exc}\nCommand: {command}\n", encoding="utf-8")
        return None
    except subprocess.TimeoutExpired as exc:
        output = matlab_env.decode_matlab_output(exc.stdout, exc.stderr)
        log_path.write_text(f"MATLAB timed out after {timeout}s\n{output}", encoding="utf-8")
        return subprocess.CompletedProcess(command, 124, output, "")

    output = matlab_env.decode_matlab_output(completed.stdout, completed.stderr)
    log_path.write_text(output, encoding="utf-8")
    return subprocess.CompletedProcess(command, completed.returncode, output, "")


def is_environment_failure(result: subprocess.CompletedProcess[str] | None, log_text: str) -> bool:
    if result is None:
        return True
    if result.returncode == 9009:
        return True
    return any(marker.lower() in log_text.lower() for marker in ENV_FAILURE_MARKERS)


def get_matlab_path() -> Path | None:
    data = matlab_env.load_env(silent=True)
    if not data.get("matlab_exe"):
        data = matlab_env.detect(include_saved=False)
    path = data.get("matlab_exe")
    return Path(path) if path else None


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Run MATLAB batch commands for a project.")
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--entry", help="Entry .m script to run, relative to project root")
    parser.add_argument("--command", help="Raw MATLAB command to execute instead of --entry")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--log-dir", help="Directory for logs; default is <project>/.codex-matlab/logs")
    parser.add_argument("--checkcode", action="store_true", help="Run checkcode over project .m files before entry/command")
    args = parser.parse_args()

    project_root = Path(args.project_root).resolve()
    log_dir = Path(args.log_dir).resolve() if args.log_dir else project_root / ".codex-matlab" / "logs"
    batch = build_batch(project_root, args.entry, args.command, args.checkcode)

    matlab_exe = get_matlab_path()
    if not matlab_exe:
        print("No runnable MATLAB executable was detected. Install MATLAB or set MATLAB_EXE, then retry.", file=sys.stderr)
        return 2

    log_path = log_dir / f"matlab-run-{timestamp()}.log"
    result = run_once(matlab_exe, batch, log_path, args.timeout)
    log_text = log_path.read_text(encoding="utf-8", errors="replace")

    retry_log_path = None
    if result is None or (result.returncode != 0 and is_environment_failure(result, log_text)):
        redetect = matlab_env.detect(include_saved=False)
        new_path = redetect.get("matlab_exe")
        if new_path and Path(new_path) != matlab_exe:
            retry_log_path = log_dir / f"matlab-run-{timestamp()}-retry.log"
            matlab_exe = Path(new_path)
            result = run_once(matlab_exe, batch, retry_log_path, args.timeout)
            log_path = retry_log_path
            log_text = log_path.read_text(encoding="utf-8", errors="replace")

    summary = {
        "matlab_exe": str(matlab_exe),
        "project_root": str(project_root),
        "entry": args.entry,
        "command": args.command,
        "log_path": str(log_path),
        "returncode": None if result is None else result.returncode,
        "retried_log_path": str(retry_log_path) if retry_log_path else None,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if result is None else result.returncode


if __name__ == "__main__":
    sys.exit(main())
