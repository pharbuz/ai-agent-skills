# Limits and constraints

| Item | Limit | Notes |
|---|---|---|
| Triggers per workflow | 1 | API run always possible for live workflows |
| Simple workflow tasks | 1 | No conditions/options/result |
| Workflow input (defaults) | 10 MB | Merged with runtime input |
| Workflow result | 10 MB, must be a JSON object | Otherwise execution fails |
| Action result | 6 MB minus log size | Run JavaScript result too |
| JS / app function I/O | 5 MB (runtime reference) | Conflicts with 6 MB above — stay below 5 MB |
| Action runtime | 120 s per invocation | Cannot be increased |
| JS memory | 256 MB | |
| Third-party JS imports | 6 MB combined | Host must be allowlisted |
| Task timeout | default 3600 s, max 7 days (604,800 s) | Terraform docs: default 15 min |
| Wait before | default 0, max 86,400 s | |
| Retry (UI defaults) | 2 retries, 30 s delay, failed loop iterations only | Terraform: count 1–99 default 1, delay 1–3600 default 1 |
| Loop concurrency | default 1 | |
| Execution retention | 30 days | = implicit max execution duration |
| Trash retention | 30 days | Trashed IDs cannot be reused |
| Sample result (saved from single-task run) | 10,000 characters | |
| Event trigger matcher | 1,000 characters compiled | Includes form fields |
| Event-triggered executions | `hourlyExecutionLimit` per workflow per hour (default 1,000; maximum not documented) | Throttled up to 1 h |
| Interval trigger | 1–720 minutes | |
| Cron | 5 fields, Debian syntax | No seconds, no `?` |
| Problem minimum duration | 5, 10, 15, 30, 60, 120, 240, 1440, 10080 min | |
| Scheduling rule preview | 182 days | |
| Schedule `count` filter | API default 10, min 1 | Terraform docs: max 10 |
| DQL task defaults | last 2 h, 1,000 records | UTC time zone |
| Approval request | 24 h | Decline/timeout → Error |
| Email action | ≤ 10 recipients per To/Cc/Bcc, ≤ 256 KiB message | No trial environments |
| Text Processing | path 4,000 chars / 100 segments; JSON depth 1,000; YAML depth 500 | |
| Generative AI prompt / context | 5,000 / 20,000 chars | |
| Agentic AI prompt / context / instructions | 10,000 / 200,000 / 5,000 chars | ≤ 20 tools; 120 s |
| AI requests | 50 per user, 150 per environment per 15 min | Shared with all AI features |

## Documented contradictions

| Topic | Source A | Source B | Guidance |
|---|---|---|---|
| Task timeout default | Workflows UI/API: 3600 s | Terraform provider: 15 min | Set explicitly |
| Retry defaults | UI: 2 / 30 s | Terraform: 1 / 1 s (example uses delay 1000) | Set explicitly |
| Result size | Workflows: 6 MB | JS runtime: 5 MB I/O | Stay below 5 MB |
| Run workflow permission | `automation:workflow:run` (one page) | IAM: `automation:workflows:run` | Use the IAM spelling |
| Calendar/rule key casing | Jinja docs: snake_case | REST: camelCase | Match the interface |
| Email sender | Email app: `no-reply@apps.dynatrace.com` | Approval email: `no-reply@dynatrace.com` | Allowlist both domains in mail filters |
| `isDeployed` on create | API/SDK default `true` | UI creates drafts | Set `false` for drafts |
| Terraform condition states | API: `OK`, `SUCCESS`, `NOK`, `ERROR`, `ANY` | Terraform docs list no `NOK` | Verify with `terraform plan` |
