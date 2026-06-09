#!/usr/bin/env python3
"""Detect and persist a MATLAB executable for Codex MATLAB automation."""

from __future__ import annotations

import argparse
import glob
import json
import locale
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = SKILL_ROOT / "state"
ENV_FILE = STATE_DIR / "env.json"
DEFAULT_TIMEOUT = 45


def configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def normalize_path(path: str | Path) -> Path:
    return Path(str(path).strip().strip('"')).expanduser()


def matlab_output_encoding() -> str:
    if os.name == "nt":
        return locale.getpreferredencoding(False) or "mbcs"
    return "utf-8"


def decode_matlab_output(stdout: bytes | None, stderr: bytes | None) -> str:
    data = (stdout or b"") + (stderr or b"")
    encodings = ["utf-8", matlab_output_encoding(), "gb18030"]
    candidates: list[str] = []
    for encoding in dict.fromkeys(encodings):
        try:
            candidates.append(data.decode(encoding, errors="replace"))
        except LookupError:
            continue

    mojibake_markers = ["\ufffd", "锟", "鍙", "浼", "杩", "銆", "鏃", "棰", "璇", "鎴", "涓", "噺"]

    def score(text: str) -> int:
        return sum(text.count(marker) for marker in mojibake_markers)

    return min(candidates, key=score) if candidates else data.decode("utf-8", errors="replace")


def candidate_paths(include_saved: bool = True) -> list[Path]:
    candidates: list[Path] = []
    env_path = os.environ.get("MATLAB_EXE")
    if env_path:
        candidates.append(normalize_path(env_path))

    if include_saved:
        saved = load_env(silent=True)
        saved_path = saved.get("matlab_exe") if saved else None
        if saved_path:
            candidates.append(normalize_path(saved_path))

    patterns = [
        "D:/MATLAB/*/bin/matlab.exe",
        "C:/Program Files/MATLAB/*/bin/matlab.exe",
        "C:/Program Files (x86)/MATLAB/*/bin/matlab.exe",
    ]
    for pattern in patterns:
        for match in glob.glob(pattern):
            candidates.append(Path(match))

    unique: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate).lower()
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


def validate_matlab(matlab_exe: Path, timeout: int = DEFAULT_TIMEOUT) -> dict[str, Any]:
    if not matlab_exe.exists():
        return {"ok": False, "reason": "path does not exist", "path": str(matlab_exe)}
    if not matlab_exe.is_file():
        return {"ok": False, "reason": "path is not a file", "path": str(matlab_exe)}

    command = [str(matlab_exe), "-batch", "disp(version); exit"]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        return {"ok": False, "reason": "validation timed out", "path": str(matlab_exe), "stderr": str(exc)}
    except OSError as exc:
        return {"ok": False, "reason": f"failed to start MATLAB: {exc}", "path": str(matlab_exe)}

    output = decode_matlab_output(completed.stdout, completed.stderr)
    return {
        "ok": completed.returncode == 0,
        "reason": "ok" if completed.returncode == 0 else f"exit code {completed.returncode}",
        "path": str(matlab_exe),
        "returncode": completed.returncode,
        "output_tail": output[-2000:],
    }


def save_env(matlab_exe: Path, validation: dict[str, Any]) -> dict[str, Any]:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "matlab_exe": str(matlab_exe),
        "validated_at": now_iso(),
        "validation": validation,
    }
    ENV_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def load_env(silent: bool = False) -> dict[str, Any]:
    if not ENV_FILE.exists():
        if silent:
            return {}
        raise FileNotFoundError(f"No MATLAB environment config found: {ENV_FILE}")
    return json.loads(ENV_FILE.read_text(encoding="utf-8"))


def detect(include_saved: bool = True, timeout: int = DEFAULT_TIMEOUT) -> dict[str, Any]:
    failures: list[dict[str, Any]] = []
    for candidate in candidate_paths(include_saved=include_saved):
        result = validate_matlab(candidate, timeout=timeout)
        if result.get("ok"):
            return save_env(candidate, result)
        failures.append(result)

    return {
        "matlab_exe": None,
        "detected_at": now_iso(),
        "failures": failures,
        "message": "No runnable MATLAB executable was detected. Install MATLAB, set MATLAB_EXE, or rerun detection after fixing the environment.",
    }


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Detect and persist MATLAB executable path.")
    parser.add_argument("command", choices=["get", "detect", "redetect", "validate"], help="Operation to run")
    parser.add_argument("--matlab-exe", help="MATLAB executable path for validate")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    args = parser.parse_args()

    if args.command == "get":
        try:
            data = load_env()
        except FileNotFoundError:
            data = detect(include_saved=False, timeout=args.timeout)
    elif args.command == "detect":
        data = detect(include_saved=True, timeout=args.timeout)
    elif args.command == "redetect":
        data = detect(include_saved=False, timeout=args.timeout)
    else:
        if not args.matlab_exe:
            parser.error("validate requires --matlab-exe")
        data = validate_matlab(normalize_path(args.matlab_exe), timeout=args.timeout)

    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0 if data.get("matlab_exe") or data.get("ok") else 2


if __name__ == "__main__":
    sys.exit(main())
