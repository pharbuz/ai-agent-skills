# DQL selection and modification commands

Use this file when choosing, ordering, computing, renaming, removing, or regrouping fields of records: `fields`, `fieldsAdd`, `fieldsKeep`, `fieldsMove`, `fieldsRemove`, `fieldsRename`. For flattening nested records see [`fieldsFlatten`](../commands/structuring-commands.md#fieldsflatten).

## Contents

- [Choosing between fields, fieldsKeep, fieldsAdd, and friends](#choosing-between-fields-fieldskeep-fieldsadd-and-friends)
- [fields](#fields)
- [fieldsAdd](#fieldsadd)
- [fieldsKeep](#fieldskeep)
- [fieldsMove](#fieldsmove)
- [fieldsRemove](#fieldsremove)
- [fieldsRename](#fieldsrename)
- [Common mistakes](#common-mistakes)

## Choosing between fields, fieldsKeep, fieldsAdd, and friends

| Need | Use | Other fields | Missing field | Expressions | Wildcards | Output order |
|---|---|---|---|---|---|---|
| Exact projection: select, compute, rename, reorder | `fields` | removed | **created** | yes (`name = expr`) | not documented | as listed |
| Add or overwrite computed fields | `fieldsAdd` | kept | created from expression | yes | no | appended; same name overrides |
| Keep a subset, possibly by pattern | `fieldsKeep` | removed | **not created** | no | yes (`"prefix.*"`) | not documented |
| Drop some fields | `fieldsRemove` | kept | – | no | yes | unchanged |
| Rename only | `fieldsRename` | kept | – | no | no | unchanged |
| Group root fields into one nested record | `fieldsMove` | kept | – | no | yes (`include`/`exclude`) | new record field |
| Spread a nested record to root level | [`fieldsFlatten`](../commands/structuring-commands.md#fieldsflatten) | kept | – | no | no | new root fields added |

Rules of thumb: use `fieldsKeep`/`fieldsRemove` with patterns to trim wide records (they may also precede [`search`](../commands/filtering-commands.md#search)); use `fields` for the final shape of a result; use `fieldsAdd` mid-pipeline when other fields are still needed.

## fields

Keeps only the specified fields, in the specified order. Can compute and rename via `name = expression`.

**Syntax**
```
fields fieldName [= Expression] [, ...]
```

**Returns:** records containing only the listed fields, ordered as listed.

**Notes:**
- A listed field not present in the input is **created**, unlike `fieldsKeep`.
- An unaliased expression becomes the column name verbatim, e.g. `concat(status, ": ", event)`.
- Useful to reveal hidden fields such as `dt.system.sampling_ratio` (see [`fetch` sampling](../commands/data-source-commands.md#fetch)).

```dql
data record(event = "failed to find product",
            dt.smartscape.k8s_cluster = toSmartscapeId("K8S_CLUSTER-AA878F46BF6A5113"),
            k8s.namespace.name = "unguard",
            k8s.pod.uid = "d3e93267-e7f9-4a2d-b5df-dc2ac226a7ce",
            status = "NONE")
| fields concat(status, ": ", event),
         smartscapeId = dt.smartscape.k8s_cluster,
         uid = upper(k8s.pod.uid)
// -> columns: concat(status, ": ", event) | smartscapeId | uid
```
```dql
fetch logs
| fields timestamp, severity = lower(loglevel), content
```

## fieldsAdd

Evaluates expressions and appends new fields or replaces existing ones; all other fields stay.

**Syntax**
```
fieldsAdd fieldName [= Expression] [, ...]
```

**Notes:**
- **Warning:** an added field with the same name as an existing one overrides it; DQL returns the warning "The field `<fieldName>` overrides an existing field."
- Multi-branch conditional values (documented pattern): one `fieldsAdd` per alternative; the first `if` needs no `else:`, every later one must pass the field itself as `else:` so earlier results are kept. See [conditional functions](../functions/conditional-functions.md).

```dql
fetch logs
| fieldsAdd severity = lower(loglevel)
```
```dql
data record(type = "event", count = 4, month = 3),
     record(type = "event", count = 3, month = 5),
     record(type = "event", count = 6, month = 9)
| fieldsAdd quarter = if(month >= 1 and month <= 3, "Q1")
| fieldsAdd quarter = if(month >= 4 and month <= 6, "Q2", else: quarter)
| fieldsAdd quarter = if(month >= 7 and month <= 9, "Q3", else: quarter)
| fieldsAdd quarter = if(month >= 10 and month <= 12, "Q4", else: quarter)
// -> Q1, Q2, Q3
```

## fieldsKeep

Keeps the selected fields (by name or pattern) and removes the rest. Unlike `fields`, a listed field that does not exist is not created.

**Syntax**
```
fieldsKeep fieldNameOrPattern [,...]
```

**Notes:**
- Patterns are quoted strings with `*` matching zero or more characters anywhere in the field name, e.g. `"dt.smartscape.*"`.
- Wildcard limits: max 64 wildcard characters per pattern; consecutive wildcards (`**`) are not supported.
- No expressions or renaming.

```dql
fetch logs
| fieldsKeep timestamp, content, "dt.smartscape.*"
```

## fieldsMove

Moves root-level fields matching `include` patterns (minus `exclude` patterns) into a new nested record field, removing them from the root. Counterpart of [`fieldsFlatten`](../commands/structuring-commands.md#fieldsflatten).

**Syntax**
```
fieldsMove fieldName [, include: {pattern [, ...]}] [, exclude: {pattern [, ...]}]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| fieldName | field identifier | yes | – | Name of the new nested record field. |
| include | list of field names/patterns | optional* | – | Root-level fields to move, e.g. `{"k8s.*"}`. |
| exclude | list of field names/patterns | optional* | – | Fields to leave at root level, e.g. `{k8s.namespace.name}`. |

\* At least one of `include` or `exclude` is required (prevents accidentally moving all fields).

**Returns:** the input record without the moved fields, plus `fieldName` holding a record whose keys keep their full original names (e.g. `k8s.pod.name`, not `pod.name`).

```dql
data record(event = "failed to find product", status = "NONE",
            k8s.namespace.name = "unguard",
            k8s.pod.name = "unguard-user-simulator-28334535-tqqxt",
            k8s.pod.uid = "d3e93267-e7f9-4a2d-b5df-dc2ac226a7ce")
| fieldsMove k8s, include: {"k8s.*"}, exclude: {k8s.namespace.name}
// -> event | status | k8s.namespace.name | k8s = {k8s.pod.name: ..., k8s.pod.uid: ...}
```

## fieldsRemove

Removes the given fields (by name or pattern) from the result.

**Syntax**
```
fieldsRemove fieldNameOrPattern [,...]
```

**Notes:**
- Same pattern rules as `fieldsKeep`: quoted string, `*` anywhere, max 64 wildcards, no `**`.

```dql
fetch logs
| fieldsAdd severity = lower(loglevel)
| fieldsRemove loglevel, "k8s.cluster.*"
```

## fieldsRename

Renames fields; all other fields stay.

**Syntax**
```
fieldsRename fieldName = originalName, [,...]
```

**Notes:**
- New name on the left, existing field on the right. Backtick-quoted names are accepted, e.g. `` `smartscapeId` = dt.smartscape.k8s_cluster ``.
- **Warning:** if the new name equals an existing field, the renamed field overrides it, with the warning "The field `<fieldName>` overrides an existing field."

```dql
fetch logs
| fieldsRename severity = loglevel, source = log.source, logmessage = content
```

## Common mistakes

- `fieldsKeep severity = lower(loglevel)` -> `fieldsKeep` takes names/patterns only; use `fields` or `fieldsAdd`.
- `fieldsKeep dt.smartscape.*` (unquoted) -> patterns are quoted strings: `"dt.smartscape.*"`.
- `fieldsRemove "k8s.**"` -> consecutive wildcards are not supported.
- Expecting `fieldsKeep missing_field` to produce a null column -> only `fields` creates missing fields.
- `fields a` when you still need the other fields downstream -> `fields` drops everything not listed; use `fieldsAdd`.
- `fieldsRename loglevel = severity` meant as old -> new -> syntax is `newName = originalName`.
- Accidentally shadowing a field with `fieldsAdd`/`fieldsRename` -> watch for the "overrides an existing field" warning.
- `fieldsMove k8s` without `include`/`exclude` -> at least one is required.
- Expecting `fieldsMove` to strip prefixes -> moved fields keep their full names inside the new record.
