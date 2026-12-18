"""List the parity trials that stopped on a model API error, on either side.

Harbor's claude-code agent raises an ApiError (rate limit, overload, server
error, lost connection, ...) when Claude Code exits non-zero and its output
matches one of the agent's ERROR_PATTERNS; the match furthest toward the end of
the output decides the error. The trial's result.json records it under
exception_info. This script applies the same test to the original side: a run
the fork's runner recorded as "Agent exited with code N", whose Claude Code
output (dabench/agent_output.txt, written by run.py) gives an ApiError under
Harbor's own classification. Such trials are rerun on their own side; they are
not low scores.

Run with Harbor 0.27.0, so the patterns are Harbor's own:

    uvx --from harbor==0.27.0 python harbor_parity/api_errors.py --fork output/parity-r1/claude-code-parity-r1-<id>
    uvx --from harbor==0.27.0 python harbor_parity/api_errors.py --harbor <harbor jobs dir>/<job name>

Prints one line per affected task (task id, error type) and a count.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from harbor.agents.installed.base import AgentSafetyRefusalError, ApiError
from harbor.agents.installed.claude_code import ClaudeCode

PATTERNS = [(re.compile(p.pattern, re.IGNORECASE), p.exception) for p in ClaudeCode.ERROR_PATTERNS]
API_ERROR_NAMES = {exc.__name__ for _, exc in PATTERNS if issubclass(exc, ApiError)} | {ApiError.__name__}


def classify(output: str) -> type | None:
    """The error class Harbor's _classify_exec_error gives a failed command with this output."""
    skip_asr = "model_refusal_fallback" in output and "model_refusal_no_fallback" not in output
    last = None
    for compiled, exc in PATTERNS:
        if skip_asr and exc is AgentSafetyRefusalError:
            continue
        for m in compiled.finditer(output):
            if last is None or m.end() > last[0]:
                last = (m.end(), exc)
    return last[1] if last else None


def fork_side(run_dir: Path) -> list[tuple[str, str]]:
    hits = []
    for result_path in sorted(run_dir.glob("*/dabench/result.json")):
        task = result_path.parent.parent.name
        result = str(json.loads(result_path.read_text()).get("result", ""))
        if not result.startswith("Agent exited with code"):
            continue
        out_path = result_path.parent / "agent_output.txt"
        if not out_path.exists():
            hits.append((task, "unknown (no agent_output.txt)"))
            continue
        exc = classify(out_path.read_text(errors="replace"))
        if exc is not None and issubclass(exc, ApiError):
            hits.append((task, exc.__name__))
    return hits


def harbor_side(job_dir: Path) -> list[tuple[str, str]]:
    hits = []
    for result_path in sorted(job_dir.glob("*/result.json")):
        info = json.loads(result_path.read_text()).get("exception_info") or {}
        if info.get("exception_type") in API_ERROR_NAMES:
            hits.append((result_path.parent.name.rsplit("__", 1)[0], info["exception_type"]))
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    side = ap.add_mutually_exclusive_group(required=True)
    side.add_argument("--fork", type=Path, help="a run's output dir on the original side")
    side.add_argument("--harbor", type=Path, help="a Harbor job dir")
    args = ap.parse_args()
    hits = fork_side(args.fork) if args.fork else harbor_side(args.harbor)
    for task, kind in hits:
        print(f"{task}\t{kind}")
    print(f"{len(hits)} trial(s) stopped on a model API error")
    return 0


if __name__ == "__main__":
    sys.exit(main())
