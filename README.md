<div align= "center">
    <h1>AgenticDataBench: A Comprehensive Benchmark for Data Agents</h1>
</div>


<p align="center">
  <a href="#-leaderboard">Leaderboard</a> •
  <a href="#-submit-your-results">Submit Your Results</a> •
  <a href="#-data">Benchmark Data</a> •
  <a href="#-quickstart">QuickStart</a> •
  <a href="#-contact">Contact</a>
</p>

<br>

<div align="center">
<img src="docs/img/example.png" width="600px">
</div>

<br>

AgenticDataBench is a comprehensive benchmark for evaluating LLM-based data agents that automate real-world data science workflows. It addresses the lack of rigorous evaluation by providing diverse, realistic tasks with fine-grained ground-truth labels.

The benchmark spans 15 domains, including real B2B fintech use cases, and is structured around reusable data science skills—core operational patterns extracted from large-scale task solutions (see [`skill_cluster`](./skill_cluster)). It combines curated real-world tasks with systematically generated ones (see [`generator`](./generator)) to ensure broad coverage and minimal redundancy.

AgenticDataBench enables detailed evaluation of data agents, offering both overall accuracy and fine-grained, skill-level performance insights.

## Harbor parity (branch `harbor-adapter-v1.2.2`)

This branch is the original side of the parity experiment for the Harbor adapter
([harbor-index/adapters#53](https://github.com/harbor-index/adapters/pull/53)). It is
upstream at `b2a8336` (v1.2.2) plus:

- `b9c8f98`: the agent's chart `.npy` is loaded without running code from it.
- `f813ffe`, `4549c1a`: a chart check grades the chart file the task asks for, and a chart
  file that is missing or can't be read scores 0 on that check.
  The adapter's grader has the same changes; otherwise both sides grade with upstream's
  metrics and evaluator at `b2a8336`, unchanged.
- `9f2d083`: the testbed runs again (Debian archive mirror; `evaluate.py` no longer needs the
  `steps` field that the Claude Code runner doesn't write). Its fallback for a task without
  `post_process_func` never runs here: every chart task has the field.
- `0a40bbf`, `3b41469`, `d6597e2`: Claude Code starts exactly as Harbor 0.27.0's
  `claude-code` agent does, in the adapter's task image.
- `5247b30`, and the per-task CPU and memory limits (`e25c5d2`): the chart helper and the
  container limits match the adapter's.
- `harbor_parity/parity_tasks.txt`: the adapter's 50-task parity split (`--split parity`,
  seed 0); `harbor_parity/task_resources.json`: the CPU and memory limits of the adapter's
  tasks.

The `harbor-adapter-7587cd6` branch is this setup on upstream `7587cd6` (v1.2.1), the
`harbor-adapter-078b4f4` branch on upstream `078b4f4`, and the
`harbor-adapter` branch on upstream `e81dda8`.

Run the parity subset from `testbed/`, with the same `ANTHROPIC_API_KEY` /
`ANTHROPIC_BASE_URL` as the Harbor side:

```bash
docker build -t claude-code da_agent/images/claude-code
# Grade with the Harbor verifier's pinned packages (Python 3.10, as in the task image):
python3.10 -m venv .venv-grader
.venv-grader/bin/pip install -r <harbor adapters repo>/src/agenticdatabench/src/agenticdatabench/task-template/environment/requirements-verifier.txt
# One run. Give each run its own --suffix and --output_dir: run.py reuses an existing experiment
# with the same suffix and skips the tasks it has already finished.
python run.py --agent claude-code --model deepseek-v4.1-flash --suffix parity-r1 --output_dir output/parity-r1 \
  --example_names "$(paste -sd, harbor_parity/parity_tasks.txt)" \
  --resource_limits harbor_parity/task_resources.json
.venv-grader/bin/python evaluate.py --output_dir output/parity-r1/claude-code-parity-r1-<id> --result_dir results/parity-r1
# evaluate.py averages over the tasks that have a result: check that it prints "Number of results: 50".
```

Checks (no model calls): `uvx --from harbor==0.27.0 python harbor_parity/test_identical_launch.py`
and `python harbor_parity/test_resource_limits.py [generated tasks dir]`.

## Community

We deeply appreciate the invaluable effort contributed by our dedicated team of developers, supportive users, and esteemed industry partners.

- [Tsinghua University](https://www.tsinghua.edu.cn/en)
- [Ant Digital Technologies, Ant Group](https://intl.antdigital.com/en)

<span id="-leaderboard"></span>

## 🏆 Leaderboard

Benchmark results are stored in [`testbed/results`](./testbed/results). Initial experiments cover [Qwen3.5-397B-A17B](https://huggingface.co/Qwen/Qwen3.5-397B-A17B), [Kimi-K2.5](https://huggingface.co/moonshotai/Kimi-K2.5), and [Claude Sonnet 4.6](https://platform.claude.com/docs/en/about-claude/models/overview) across [Smolagents](https://github.com/huggingface/smolagents), [DA-Agent](https://github.com/yiyihum/da-code/tree/main), [Claude Code](https://claude.com/product/claude-code), and [CodeX](https://github.com/openai/codex) harnesses.

<div align="center">
<img src="docs/img/cost_score_scatter.png" width="400px">
</div>

<span id="-submit-your-results"></span>

## 📮 Submit Your Results

We welcome community submissions to the [AgenticDataBench Leaderboard](https://agenticdatabench.github.io) across two tracks:

- **DevSet Evaluation (246 public tasks)**: Run your agent locally with the official evaluator (`v1.2.3`) and submit your results (`.json` / `.jsonl`) for verification and DevSet ranking.
- **TestSet Evaluation (98 private tasks)**: Submit your runnable agent code archive (`.tar.gz` or `.zip`) for sandboxed execution on the withheld private test set.

**How to submit:**

1. **Recommended (GitHub Issue Form)**: Open a [Leaderboard Submission Issue](https://github.com/AgenticDataBench/AgenticDataBench/issues/new?template=leaderboard_submission.yml) with your agent metadata, benchmark version, reported scores, and results/archive link.
2. **Email (alternative, or for private code archives)**: Send your submission to `agenticdatabench@163.com` using the subject format:
   - DevSet: `[AgenticDataBench-DevSet][Team][Method][Model]`
   - TestSet: `[AgenticDataBench-TestSet][Team][Method][Model]`

Please refer to the [submission guidelines](https://agenticdatabench.github.io) before submitting. Submissions are typically reviewed within 3–5 business days.

<span id="-data"></span>

## 📁 Benchmark Data

- **Datasets**: [Download from HuggingFace](https://huggingface.co/datasets/shawnzzzh/AgenticDataBench) → `testbed/datasets/`
- **Skills**: [`skill_cluster/data/skill-descriptions.jsonl`](./skill_cluster/data/skill-descriptions.jsonl)
- **Tasks**: [`testbed/tasks`](./testbed/tasks)
- **Ground-truth**: [`testbed/gold`](./testbed/gold)

For leaderboard integrity, we withhold 98 tasks as a private test set. These tasks will be publicly released once the benchmark loses its evaluation significance.

<span id="-quickstart"></span>

## Quickstart

### 🔑 Set API Keys

Configure your API keys in a `.env` file:

```bash
# For Qwen models (DashScope)
echo "DASHSCOPE_API_KEY=your_key_here" > .env
```

### 🔧 Installation

```bash
pip install -r testbed/requirements.txt
```

### 🚀 Run Benchmark

You can also explore task generation and skill construction via [`generator`](./generator) and [`skill_cluster`](./skill_cluster).

```bash
# For da-agent
cd testbed && ./run_da_agent.sh

# For smolagents
cd testbed && ./run_smolagents.sh

# For claude code
cd testbed && ./run_claude_code.sh

# For codex
cd testbed && ./run_codex.sh
```

After running, evaluate the results:

```bash
cd testbed
python3 evaluate.py --output_dir output/da-agent-qwen-{experiment_id}
```

The evaluator lists the tasks that have no result and prints two averages: `average_score` covers only the results found (useful when you ran a subset), and `average_score_all_tasks` covers every task in `--eval_json`, with a missing result counted as 0. The two are equal when every task has a result.

<div align="center">
<img src="docs/img/pipeline.png" width="400px">
</div>

## 📎 Citation
Feel free to cite us ([paper link](https://arxiv.org/abs/2607.01647)) if you like this project.

```bibtex
@article{sun2026agenticdatabench,
  title   = {AgenticDataBench: A Comprehensive Benchmark for Data Agents},
  author  = {Zhaoyan Sun and Shan Zhong and Daizhou Wen and Jiaxing Han and Guoliang Li and Ying Yan and Peng Zhang and Yu Su and Xiang Qi and Baolin Sun and Chengyuan Yang and Tao Fang and Huaiyu Ruan},
  journal = {Proceedings of the VLDB Endowment},
  volume  = {20},
  number  = {2},
  pages   = {452--465},
  year    = {2026},
  doi     = {10.14778/3849423.3849452},
  url     = {https://www.vldb.org/pvldb/vol20/p452-li.pdf}
}
```

<span id="-contact"></span>

## ✉️ Contact

- You may use the [Github Issues](https://github.com/AgenticDataBench/AgenticDataBench/issues) to leave feedback or anything you want to discuss
- Email: agenticdatabench@163.com
