# Bindplane API agent evaluations

Each case in [evaluations.json](evaluations.json) supplies a task and the exact expected JSON. The runner compares values and types, ignoring object key order. The case prompts request documented results where upstream schemas leave room for interpretation. The answer key stays outside the agent's evaluation workspace.

Run from the skill directory with an authenticated Codex CLI. The model and reasoning defaults are GPT-6.2 Sol and medium. The model receives an isolated temporary workspace, a read-only shell sandbox, and instructions to work offline without credentials. Evaluation uses the Codex model service and requires no Bindplane account.

```bash
python3 tests/run_evaluations.py --list
python3 tests/run_evaluations.py
python3 tests/run_evaluations.py --baseline implicit-collector-query audit-download-targeted-lookup
```

The optional baseline runs each selected prompt again in an empty workspace. Ensure `bindplane-api` is absent from globally installed skill directories when comparing with the baseline. A baseline failure is comparison data and does not change the runner's exit code. The runner prints token counts when the Codex event stream supplies them. The counts include model instructions, tool activity, and any skill context.

Activation is assessed through observable shell commands that use the skill. This is a proxy for skill use because the CLI does not expose the model's internal selection decision. The targeted audit case also requires a lookup command and checks for direct reads of a Swagger, OpenAPI, contract, or snapshot JSON file. The two negative controls check that unrelated requests produce the requested product name without observable Bindplane skill use.

On 2026-12-16, all 16 cases passed on GPT-6.2 Sol at medium reasoning effort. The two paired baseline runs also returned correct answers. For collector filtering, the run used 83,075 input tokens with the skill and 262,345 in the baseline. For audit download, it used 104,022 and 255,671 respectively. These measurements reflect one pair of runs per prompt.
