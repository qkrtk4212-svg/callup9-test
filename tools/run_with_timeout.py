#!/usr/bin/env python3
"""Run a Python verification script with a hard wall-clock timeout."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: run_with_timeout.py SECONDS SCRIPT [ARGS...]", file=sys.stderr)
        return 2
    timeout = float(sys.argv[1])
    script = Path(sys.argv[2])
    command = [sys.executable, str(script), *sys.argv[3:]]
    kwargs = {"text": True}
    if os.name == "posix":
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(command, **kwargs)
    try:
        return proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
        proc.wait()
        print(json.dumps({
            "error": "verification timeout",
            "script": str(script),
            "timeoutSeconds": timeout,
            "exitCode": 124,
            "hint": "The live scenario runner blocked before completing. Treat this as a failed extended test."
        }, ensure_ascii=False, indent=2))
        return 124


if __name__ == "__main__":
    raise SystemExit(main())
