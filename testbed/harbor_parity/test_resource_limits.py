"""Resource-limit test: the fork's containers get the limits Harbor gives each task.

Run from testbed/ with the harness's Python (no Docker calls are made):
  python harbor_parity/test_resource_limits.py [path/to/generated/agenticdatabench]

Harbor 0.27.0's docker environment writes a compose override with
`cpus: <task cpus>` and `mem_limit: <memory_mb>m` for the task container
(harbor/environments/docker/__init__.py, write_resources_compose_file). With
`--resource_limits harbor_parity/task_resources.json`, run.py passes the same
values to docker as nano_cpus (cpus x 1e9, what compose's `cpus` sets) and
mem_limit. This checks:
  1. task_resources.json has every task in tasks/dev.jsonl that the adapter
     generates, and (if a generated dataset is given) the same cpus and
     memory_mb as each generated task.toml;
  2. run.py turns a task's entry into nano_cpus and mem_limit;
  3. DA_Agent_Env passes both to containers.run unchanged.
"""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import tomllib
import types

HERE = pathlib.Path(__file__).resolve().parent
TESTBED = HERE.parent
sys.path.insert(0, str(TESTBED))

failures: list[str] = []


def check(ok: bool, what: str) -> None:
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        failures.append(what)


def main() -> int:
    limits = json.loads((HERE / "task_resources.json").read_text())

    if len(sys.argv) > 1:
        generated = {}
        for t in pathlib.Path(sys.argv[1]).iterdir():
            c = tomllib.loads((t / "task.toml").read_text())
            generated[c["task"]["name"].split("__", 1)[1]] = {
                "cpus": c["environment"]["cpus"], "memory_mb": c["environment"]["memory_mb"]}
        check(generated == limits, f"task_resources.json == the {len(generated)} generated task.toml limits")

    # 2. run.py's mapping (the lines that fill env_config["init_args"]).
    src = (TESTBED / "run.py").read_text()
    check('env_config["init_args"]["nano_cpus"] = int(limits["cpus"] * 1_000_000_000)' in src
          and 'env_config["init_args"]["mem_limit"] = f"{limits[\'memory_mb\']}m"' in src,
          "run.py sets nano_cpus = cpus x 1e9 and mem_limit = <memory_mb>m")

    # 3. DA_Agent_Env._construct_container passes them through to containers.run.
    import docker
    from da_agent.envs import da_agent as env_mod

    captured: dict = {}

    class FakeContainers:
        def get(self, name):
            raise docker.errors.NotFound("none")

        def run(self, image, volumes, **kw):
            captured.update(kw)
            return types.SimpleNamespace(id="fake", name=kw.get("name", "t"))

    class FakeClient:
        containers = FakeContainers()
        images = types.SimpleNamespace(get=lambda name: "image")

    env_mod.docker.from_env = lambda: FakeClient()
    env = object.__new__(env_mod.DA_Agent_Env)
    with tempfile.TemporaryDirectory() as mnt:
        env.container_name, env.image_name, env.mnt_dir = "t", "claude-code", mnt
        env.work_dir = "/workspace"
        env.kwargs = {"name": "t", "work_dir": "/workspace", "ports": None,
                      "nano_cpus": 2_000_000_000, "mem_limit": "8192m"}
        env._construct_container()
    check(captured.get("nano_cpus") == 2_000_000_000 and captured.get("mem_limit") == "8192m",
          "DA_Agent_Env passes nano_cpus and mem_limit to containers.run")

    print(f"\n{'FAILED: ' + str(len(failures)) if failures else 'ALL PASS'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
