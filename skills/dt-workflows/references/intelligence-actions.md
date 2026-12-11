# Dynatrace Intelligence actions (generative and agentic AI)

An **agentic workflow** is a workflow with at least one Dynatrace Intelligence action. Actions
live under **Dynatrace Intelligence** in the action picker. Action identifiers and JSON input
keys are not documented — build in the UI and copy from the export.

| Action | Purpose | Input limits |
|---|---|---|
| Prompt generative AI (formerly "Define prompt") | LLM answer to a prompt + context | Prompt ≤ 5,000 chars; Additional context ≤ 20,000; Auto-trim option; Document retrieval `Dynatrace` or `Disabled` |
| Prompt agentic AI | Agent with up to 20 selected tools (MCP gateway tools) | Prompt ≤ 10,000; Additional context ≤ 200,000; Instructions ≤ 5,000; Output format (JSON schema) optional → result `jsonOutput` (null if empty); Conversation ID to continue a conversation |
| Run agent | Ready-made agent (currently `SRE Agent`) | Prompt ≤ 10,000; Additional context ≤ 200,000 |

Preview-program actions ("Dynatrace Intelligence (Preview)") are **deprecated**, still billed,
and not migrated automatically: copy inputs, use **Change action**, paste into the GA action.

## Prerequisites

- DPS license with AI Units capability (from version 1.347+ use outside Assist/Dashboards/Notebooks
  consumes AI Units). Non-DPS licenses cannot use agentic actions.
- Generative: `davis-copilot:conversations:execute`.
- Agentic (Prompt agentic AI, Run agent): `ai:operator:execute`, `mcp-gateway:servers:invoke`,
  `mcp-gateway:servers:read`, `document:documents:read`, plus permissions of each selected tool.

## Limits

| Item | Limit |
|---|---|
| Requests per user | 50 / 15 min |
| Requests per environment | 150 / 15 min |
| Tools per agentic request | 20 |
| Agentic request processing | 120 s |

High-frequency schedules can throttle all AI features in the environment. Gate AI tasks with
conditions (e.g. only for severity ≥ error, `dt.davis.is_duplicate == false` filter) and avoid
per-event AI calls on noisy event triggers (recommendation).

## Documented usage patterns

- Problem trigger (active, categories, custom filter `dt.davis.is_duplicate == false`, optionally
  minimum duration 15 min and **Wait for root cause analysis**) → Run agent (SRE Agent, prompt
  referencing `{{ event()["display_id"] }}`) → follow-up:
  - Annotate the problem with the **Annotate and link** action (UI fields: Problem id
    `{{ event()["event.id"] }}`, Annotation name, Description `{{ result('call_sre_agent')['text'] }}`,
    Annotation source, optional Annotation id — reusing the same ID updates the existing annotation).
    Its identifier, JSON keys, and required permissions are not documented; copy from an export,
  - enrich a ticket, post to Slack/Teams, or update a notebook document.
- Cron trigger `0 8 * * 1` → Run agent weekly digest → Run JavaScript writes to a notebook.
- Continue an agent conversation: Conversation ID `{{ result("invoke-agent-1")["conversationId"] }}` (task name from the docs
  example; the skill recommends snake_case names such as `invoke_agent_1`).

Agent output fields referenced in docs: `text`, `conversationId`, `jsonOutput`. The docs' ticket
example embeds a `Basic` header from an undefined `credentialVaultToken` — do not copy that;
use a ServiceNow/Jira connector action or the credential vault pattern in
[javascript-and-sdk.md](javascript-and-sdk.md).

## Prompt-design guidance (recommendation)

- Pass structured context (`{{ event() | to_json }}`, DQL results) in **Additional context**,
  not in the prompt.
- Use an output JSON schema when a later task parses the answer; check
  `result('t')['jsonOutput']` in a custom condition before acting.
- Never let AI output directly drive destructive actions (delete, terminate, scale-to-zero)
  without an approval task in between.
