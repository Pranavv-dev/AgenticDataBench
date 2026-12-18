"""List the parity trials that stopped on a model API outage, on either side.

Harbor's claude-code agent classifies a failed launch (non-zero exit) with
ClaudeCode._classify_exec_error: for a stream-json launch it keeps only Claude
Code's error and failed-result events and matches them against the agent's
ERROR_PATTERNS, so model text and tool output that mention an error don't count.
The trial's result.json records the outcome under exception_info. This script
applies that same method, Harbor's own code, to the original side: a run the
fork's runner recorded as "Agent exited with code N" is classified from its
Claude Code output (dabench/agent_output.txt, written by run.py), with the
launch command the fork runs (harbor_claude_code.run_command).

Only outages are rerun: rate limits, exhausted usage or credit, overloads,
server errors, lost connections and stalled responses (RERUN below). A context
window overflow, an output-token limit, a safety refusal or an unknown API error
is the trial's own outcome and is not rerun.

Run with Harbor 0.27.0, so the classifier is Harbor's own:

    uvx --from harbor==0.27.0 python harbor_parity/api_errors.py --fork output/parity-r1/claude-code-parity-r1-<id>
    uvx --from harbor==0.27.0 python harbor_parity/api_errors.py --harbor <harbor jobs dir>/<job name>

Prints one line per trial to rerun (task id, error type) and a count. On the
original side, a failed run without agent_output.txt is listed separately.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from harbor.agents.installed.claude_code import ClaudeCode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from da_agent.agent import harbor_claude_code  # noqa: E402

RERUN = {
    "ApiRateLimitError",
    "ApiUsageLimitError",
    "ApiOverloadedError",
    "ApiInternalServerError",
    "ApiConnectionClosedError",
    "ApiResponseStalledError",
}
LAUNCH = harbor_claude_code.run_command("instruction")
_AGENT = ClaudeCode(logs_dir=Path(tempfile.mkdtemp()), model_name="anthropic/claude-haiku-4-5")


def classify(output: str) -> str:
    """The error Harbor's claude-code agent raises for a failed launch with this output."""
    result = SimpleNamespace(return_code=1, stdout=output, stderr="")
    return type(_AGENT._classify_exec_error(LAUNCH, result)).__name__


def fork_side(run_dir: Path) -> tuple[list[tuple[str, str]], list[str]]:
    hits, unknown = [], []
    for result_path in sorted(run_dir.glob("*/dabench/result.json")):
        task = result_path.parent.parent.name
        result = str(json.loads(result_path.read_text()).get("result", ""))
        if not result.startswith("Agent exited with code"):
            continue
        out_path = result_path.parent / "agent_output.txt"
        if not out_path.exists():
            unknown.append(task)
            continue
        kind = classify(out_path.read_text(errors="replace"))
        if kind in RERUN:
            hits.append((task, kind))
    return hits, unknown


def harbor_side(job_dir: Path) -> list[tuple[str, str]]:
    hits = []
    for result_path in sorted(job_dir.glob("*/result.json")):
        data = json.loads(result_path.read_text())
        kind = (data.get("exception_info") or {}).get("exception_type")
        if kind in RERUN:
            hits.append((data.get("task_name") or result_path.parent.name.rsplit("__", 1)[0], kind))
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    side = ap.add_mutually_exclusive_group(required=True)
    side.add_argument("--fork", type=Path, help="a run's output dir on the original side")
    side.add_argument("--harbor", type=Path, help="a Harbor job dir")
    args = ap.parse_args()
    unknown = []
    if args.fork:
        hits, unknown = fork_side(args.fork)
    else:
        hits = harbor_side(args.harbor)
    for task, kind in hits:
        print(f"{task}\t{kind}")
    print(f"{len(hits)} trial(s) stopped on a model API outage")
    for task in unknown:
        print(f"{task}\tfailed run with no agent_output.txt (check by hand)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
