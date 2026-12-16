#!/usr/bin/env python3
"""Run the offline Bindplane API agent cases with a local Codex CLI."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


TESTS = Path(__file__).resolve().parent
SKILL = TESTS.parent
SNAPSHOT = re.compile(r"(?:openapi|swagger|contract|snapshot)[^/\s]*\.json", re.I)


def summarize_trace(events):
    commands = []
    usage = {}
    for line in events.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        item = event.get("item", {})
        if event.get("type") == "item.completed" and item.get("type") == "command_execution":
            commands.append(item["command"])
        if event.get("type") == "turn.completed":
            usage = event.get("usage", {})
    return commands, usage


def grade(case, response, commands, with_skill):
    if json.dumps(response, sort_keys=True) != json.dumps(case["expected"], sort_keys=True):
        return f"expected {case['expected']!r}, received {response!r}"
    if not with_skill:
        return None

    # Activation is observable when Codex actually reads the entrypoint, or
    # follows its instructions to another skill file or tool.
    skill_reads = [
        command for command in commands
        if re.search(r"bindplane-api[/ ]|lookup_api\.py", command)
    ]
    if case.get("skill_use") == "expected" and not skill_reads:
        return "no observable Bindplane skill use in shell trace"
    if case.get("skill_use") == "forbidden" and skill_reads:
        return "Bindplane skill appeared in the shell trace of an unrelated task"
    if case.get("targeted_reads_only"):
        if not any("lookup_api.py" in command for command in commands):
            return "no targeted lookup command observed"
        if any(SNAPSHOT.search(command) for command in commands):
            return "direct snapshot access observed"
    return None


def run_case(case, options, with_skill):
    with tempfile.TemporaryDirectory(prefix="bindplane-api-eval-") as directory:
        workspace = Path(directory)
        if with_skill:
            shutil.copytree(
                SKILL, workspace / ".agents/skills/bindplane-api",
                ignore=shutil.ignore_patterns("tests", "__pycache__", "*.pyc"),
            )
        answer = workspace / "answer.json"
        prompt = (
            case["prompt"]
            + "\nWork offline. Do not send API requests, access credentials, or change files."
            + " Return one bare JSON object with the requested keys and no explanatory text."
        )
        # Relative project skill discovery works in a trusted working directory.
        # This command-scoped override avoids changing the user's trust settings.
        command = [
            "codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
            "--sandbox", "read-only", "--json", "--color", "never",
            "-C", str(workspace), "-m", options.model,
            "-c", f"projects.{json.dumps(str(workspace))}.trust_level=\"trusted\"",
            "-c", f"model_reasoning_effort={json.dumps(options.effort)}",
            "-o", str(answer), prompt,
        ]
        environment = {
            key: value for key, value in os.environ.items()
            if "BINDPLANE" not in key.upper()
        }
        try:
            completed = subprocess.run(
                command, capture_output=True, text=True, timeout=options.timeout,
                env=environment, check=False,
            )
        except subprocess.TimeoutExpired:
            return "runner timeout", {}
        if completed.returncode:
            detail = completed.stderr.strip().splitlines()[-1:] or ["see Codex CLI connectivity"]
            return f"Codex exit {completed.returncode}: {detail[0]}", {}
        commands, usage = summarize_trace(completed.stdout)
        try:
            response = json.loads(answer.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return "Codex returned no valid JSON object", usage
        return grade(case, response, commands, with_skill), usage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*", help="case IDs to run (default: all)")
    parser.add_argument("--list", action="store_true", help="list case IDs and exit")
    parser.add_argument("--baseline", action="store_true", help="also run selected cases without the skill")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--timeout", type=int, default=180, help="seconds per case")
    options = parser.parse_args()
    cases = {case["id"]: case for case in json.loads((TESTS / "evaluations.json").read_text())}
    if options.list:
        print("\n".join(cases))
        return 0
    if not shutil.which("codex"):
        parser.error("codex CLI is required")
    if unknown := set(options.cases) - cases.keys():
        parser.error(f"unknown case IDs: {', '.join(sorted(unknown))}")

    failures = 0
    for case_id in options.cases or cases:
        for with_skill in (True, False) if options.baseline else (True,):
            mode = "with skill" if with_skill else "baseline"
            failure, usage = run_case(cases[case_id], options, with_skill)
            # Baseline failures are comparison data and do not fail the suite.
            failures += int(with_skill and bool(failure))
            usage_summary = f" {json.dumps(usage, sort_keys=True)}" if usage else ""
            print(f"{case_id} ({mode}): {failure or 'PASS'}{usage_summary}", flush=True)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
