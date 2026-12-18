"""api_errors.py classifies the original side's failed runs as Harbor's claude-code agent does.

Run with Harbor 0.27.0: uvx --from harbor==0.27.0 --with pytest pytest harbor_parity/test_api_errors.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("harbor")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import api_errors  # noqa: E402


def _stream(*events) -> str:
    return "\n".join(json.dumps(e) for e in events) + "\n"


def test_error_words_in_model_text_are_not_an_outage():
    out = _stream(
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "Hit a rate limit; Too Many Requests."}]}},
        {"type": "result", "subtype": "error_max_turns", "is_error": True, "result": ""},
    )
    assert api_errors.classify(out) not in api_errors.RERUN


def test_error_words_in_tool_output_are_not_an_outage():
    out = _stream(
        {"type": "user", "message": {"content": [{"type": "tool_result", "content": "requests: API Error 503"}]}},
        {"type": "result", "subtype": "success", "is_error": False, "result": "done"},
    )
    assert api_errors.classify(out) not in api_errors.RERUN


def test_an_overloaded_result_is_an_outage():
    out = _stream(
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "hi"}]}},
        {"type": "result", "subtype": "success", "is_error": True, "result": "API Error: Overloaded"},
    )
    assert api_errors.classify(out) == "ApiOverloadedError"


def test_fork_side_lists_outages_and_runs_without_output(tmp_path):
    def task(name, result, output=None):
        d = tmp_path / name / "dabench"
        d.mkdir(parents=True)
        (d / "result.json").write_text(json.dumps({"result": result}))
        if output is not None:
            (d / "agent_output.txt").write_text(output)

    task("outage", "Agent exited with code 1",
         _stream({"type": "result", "subtype": "success", "is_error": True, "result": "API Error: Overloaded"}))
    task("crash", "Agent exited with code 2", "Segmentation fault\n")
    task("fine", "Task completed")
    task("no_log", "Agent exited with code 1")

    hits, unknown = api_errors.fork_side(tmp_path)
    assert hits == [("outage", "ApiOverloadedError")]
    assert unknown == ["no_log"]


def test_harbor_side_reruns_only_outages(tmp_path):
    for name, kind in [("a__1", "ApiOverloadedError"), ("b__2", "ContextWindowExceededError"),
                       ("c__3", "NonZeroAgentExitCodeError")]:
        (tmp_path / name).mkdir()
        (tmp_path / name / "result.json").write_text(
            json.dumps({"task_name": name.split("__")[0], "exception_info": {"exception_type": kind}}))
    assert api_errors.harbor_side(tmp_path) == [("a", "ApiOverloadedError")]
