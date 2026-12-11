# Jinja expressions in workflows

- `{{ ... }}` outputs a value; `{% ... %}` is control flow (`if/elif/else`, `for/else`,
  `set`, `loop.index`, `loop.first`, `loop.last`, `loop.length`).
- Allowed in any action input **except Run JavaScript** (prevents code injection). In JS use the SDK.
- Also usable in task options (wait before, loop list, custom conditions) and the workflow result.
- Expressions run in the actor's context — `executions()`, `workflows()`, `calendars()` return
  only what the actor may read.
- Expressions return native objects (lists, dicts), not JSON. Where an action needs a list
  (e.g. email recipients), the expression must evaluate to a list such as `["a@example.com"]`.
  Keep such inputs to a single `{{ }}` — surrounding text turns the value into a string
  (standard Jinja rendering; recommendation).

## Functions

| Function | Returns / usage |
|---|---|
| `event()` / `event('key')` | Trigger event. Dotted keys need bracket access: `event()['event.id']`, `event()['display_id']`, `event().get('k', 'default')`. Empty for non-event triggers. |
| `execution()` (alias `workflow_execution()`) | `id`, `state`, `started_at`, `workflow` (`id`, `title`, `actor`, `link`), `input`, `params`. |
| `input()` / `input('prop')` | Merged workflow input. |
| `result('task')` / `result('task.key')` | Direct predecessor result. Bracket access: `result('t')['records']`. |
| `task()` / `task('name')` | Task object (name, input, state, result, …). |
| `environment()` | `.id`, `.url` of the environment. |
| `connection('<schema>', '<name>')` | Resolve a connection ID by name, e.g. `connection('app:dynatrace.slack:connection', '<CONNECTION_NAME>')`. |
| `now(tz?)` | Datetime; use `.strftime('%Y-%m-%d')`. |
| `timedelta(days=, hours=, minutes=, seconds=, weeks=, milliseconds=, microseconds=)` | Date math: `(now() - timedelta(hours=1)).isoformat()`. |
| `executions(id or workflow=, limit=, order='-created_at')` | Past executions. |
| `workflows()` | Workflows visible to the actor. |
| `calendars(id, ...)` | Business calendars. |
| `scheduling_rules()`, `scheduling_rules_includes(id, date, format=, count=)`, `scheduling_rules_preview(id, start=, format=, count=)` | Rule checks; preview returns `next_executions`. |
| `seconds_before('hh:mm:ss', 'TZ')` | Seconds until a wall-clock time — for `waitBefore`. |
| `problem_link()` | Link to the triggering problem (problem trigger only). |

## Workflow-specific filters

`base64decode`, `base64encode`, `bool`, `dict2items`, `items2dict(key_name=, value_name=)`,
`format_number(trailing_digits, decimal_separator, thousand_separator)`, `from_json`, `to_json`,
`from_yaml`, `to_yaml`, `from_formdata`, `json_query` (JMESPath), `md_table(cols, header=)`,
`regex_findall`, `regex_replace(..., count=, mandatory_count=)`, `regex_search(..., groups)`,
`validate_regex`, `ternary(a, b, none_val=)`, `to_datetime(fmt, timezone=)`, `truncate`
(default 255), `unique`, plus standard Jinja filters (`default`, `first`, `last`, `join`,
`length`, `lower`, `upper`, `capitalize`, `replace`, `trim`, …).

## Idioms

```jinja
{{ event()['event.name'] | default('Dynatrace problem') }}
{{ result('query_errors')['records'] | length > 0 }}
{{ result('query_errors') | md_table(['host.name', 'count()'], header=['Host', 'Errors']) }}
{{ event()['affected_entity_ids'] | join(', ') }}
{{ result('get_owners')['owners'] | json_query('[].email') }}
{{ (now('Europe/Vienna') - timedelta(days=1)).strftime('%Y-%m-%d') }}
{{ result('http_call')['json'] | to_json }}
```

Field names such as `affected_entity_ids` and `owners` above are illustrative — check the actual
event/result in a sample result or a test run before relying on them.

Loop over records in a message:

```jinja
{% for r in result('query_errors')['records'] %}
- {{ r['host.name'] }}: {{ r['count()'] }}
{% else %}
No errors.
{% endfor %}
```

`md_table` is documented on the whole DQL task result (`result('t') | md_table`) or on a list of
objects; optional column list and `header=` labels (same count as columns).

## Escaping

- Literal braces: `{{ '{{' }}` and `{{ '}}' }}` (needed e.g. for Text Processing content).
- In Monaco JSON templates escape again for Go templating: ``{{`{{`}}`` and ``{{`}}`}}``.
- Use `{% raw %}...{% endraw %}` for longer literal blocks (standard Jinja).

## Common errors

| Error | Cause |
|---|---|
| Undefined variables | `result()` of a non-predecessor, typo in task name, or key missing. |
| Error evaluating input | Jinja syntax error or invalid filter arguments; templates in connector messages are a common source. |
| Value is a string, not a list | Expression combined with other text; make the input a single `{{ }}`. |
| `event()` empty | Workflow not event-triggered, or run manually. |
