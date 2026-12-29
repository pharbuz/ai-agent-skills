# API and deployment

- [Safety](#safety)
- [UI](#ui)
- [Configuration API v1](#configuration-api-v1)
- [Sharing](#sharing)
- [Monaco](#monaco)
- [Moving between environments](#moving-between-environments)

## Safety

Every request below contacts the user's cluster. Do not run one unless the user
asked for it. Read tokens from an environment variable; never write them into a
file or chat. Before an update, save the current dashboard as a backup.

## UI

**[Doc]**

- *Import dashboard* on the dashboards page adds a **new** dashboard.
- Uploading in the dashboard's settings under *Dashboard JSON* **overwrites**
  the open dashboard. Saving there checks only the syntax.
- A preset cannot be edited directly; clone it.

## Configuration API v1

Base URL for Managed:

```text
https://{your-domain}/e/{your-environment-id}/api/config/v1
```

Token scopes: `ReadConfig` to read, `WriteConfig` to write or validate. Header:
`Authorization: Api-Token <token>`.

| Operation | Request | Success |
|---|---|---|
| List | `GET /dashboards`, filters `owner`, `tags` | 200 |
| Read | `GET /dashboards/{id}` | 200 |
| Validate new | `POST /dashboards/validator` | 204 |
| Create | `POST /dashboards`, no `id` in the body | 201 |
| Validate update | `POST /dashboards/{id}/validator` | 204 |
| Update | `PUT /dashboards/{id}`, body `id` equal to the path | 204, or 201 if it did not exist |
| Delete | `DELETE /dashboards/{id}` | 204 |

The validators change nothing, yet they need a write token. A 400 response lists
the problems in `error.constraintViolations`. Validation covers the payload, not
whether tiles show data.

`GET /dashboards/migrateAll` **modifies** dashboards despite being a GET: it
converts Custom Charting tiles. Do not call it to look around.

```bash
curl -sS -X POST "$DT_BASE_URL/api/config/v1/dashboards/validator" \
  -H "Authorization: Api-Token $DT_API_TOKEN" \
  -H "Content-Type: application/json" \
  --data @dashboard.json -w '\nHTTP %{http_code}\n'
```

`DT_BASE_URL` is `https://{your-domain}/e/{your-environment-id}`.

Safe update: GET and store, edit, offline check with `--baseline`, server
validator, user approval, PUT, GET again and compare.

## Sharing

New dashboards are private to the owner. `shared` in `dashboardMetadata` switches
link sharing. Fine-grained access uses `PUT /dashboards/{id}/shareSettings`.
Payload:

```json
{
  "id": "REPLACE_DASHBOARD_ID",
  "enabled": true,
  "preset": false,
  "permissions": [
    { "type": "GROUP", "id": "REPLACE_GROUP_ID", "permission": "VIEW" }
  ],
  "publicAccess": { "managementZoneIds": [] }
}
```

`permissions` and `publicAccess` are required. Type is `USER`, `GROUP`, or `ALL`
(no `id`); permission is `VIEW` or `EDIT`. Management zones in `publicAccess`
allow access **without login**; add them only on explicit request.

## Monaco

Configuration as Code supports dashboards on Managed with the API type
`dashboard`. **[Doc]**

```yaml
configs:
  - id: checkout-health
    type:
      api: dashboard
    config:
      name: Checkout health
      template: checkout-health.json
      parameters:
        owner:
          type: environment
          name: DASHBOARD_OWNER
        zoneId:
          type: reference
          configType: builtin:management-zones
          configId: checkout-zone
          property: id
```

In the template, use the parameters:

```json
{
  "dashboardMetadata": {
    "name": "{{ .name }}",
    "owner": "{{ .owner }}",
    "shared": true,
    "dashboardFilter": {
      "timeframe": "-2h",
      "managementZone": { "id": "{{ .zoneId }}" }
    }
  },
  "tiles": []
}
```

- A template is **not** a valid API payload until Monaco renders it.
- Literal `{{` and `}}` in a dashboard must be escaped as described in the
  Monaco docs. `monaco download` does that automatically.
- Dashboard names are not unique. See the docs on non-unique names before
  renaming a config `id`, or you may create a duplicate.
- Sharing has its own type, `dashboard-share-settings`, scoped to a dashboard.
- Whether to use `management-zone` or `builtin:management-zones` as
  `configType` depends on how the project defines zones.

## Moving between environments

These values must be mapped again: management zone IDs, entity IDs in
`assignedEntities`, filters, and selectors, SLO IDs, calculated and custom metric
keys, owner, absolute links, groups in share settings.

The validator lists hard-coded entity IDs. Search for the rest by hand.
