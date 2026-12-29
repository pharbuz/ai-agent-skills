# Workflow actions

How to extend Dynatrace Workflows from an app: custom actions with a configuration widget, tests, workflows that run app functions, intents that prefill workflows, and the automation client.

## Contents

- [Choose the approach](#choose-the-approach)
- [Create an action](#create-an-action)
- [Action function](#action-function)
- [Validate input](#validate-input)
- [Action widget](#action-widget)
- [Automation components](#automation-components)
- [Widget design rules](#widget-design-rules)
- [Connections](#connections)
- [Evolve and deprecate](#evolve-and-deprecate)
- [Test an action](#test-an-action)
- [Workflow intents](#workflow-intents)
- [Automation client](#automation-client)
- [Limits and mistakes](#limits-and-mistakes)
- [Sources](#sources)

## Choose the approach

| Goal | Use |
| --- | --- |
| Reusable step that other users configure in Workflows | Custom action |
| Run your own app function on a schedule or event | Run JavaScript task, see [app-functions](app-functions.md#scheduling) |
| Let a user create a workflow from your app | [Workflow intent](#workflow-intents) |
| Create, run or read workflows from your app | [Automation client](#automation-client) |
| Slack, Jira, ServiceNow and similar | Check the existing Dynatrace connectors first |

An action has two parts. The **widget** is a React form that stores the task input at design time. The **action function** is an app function that the AutomationEngine calls at runtime with the input, after it has resolved all expressions. The function's return value is the task result.

## Create an action

```bash
npx dt-app action create create-ticket
```

| Generated | Purpose |
| --- | --- |
| `actions/create-ticket.action.ts` | Action function |
| `actions/create-ticket.widget.tsx` | Widget |
| `ui/assets/create-ticket.sample-result.json` | Sample result shown to workflow authors |
| `settings/schemas/*.schema.json`, `settings/local-mock-data/values.json` | Connection schema `create-ticket-connection` and mock data |
| `actions/*.test.ts(x)`, Jest and tsconfig files | Tests. Skip them with `--skip-tests`. |
| `app.config.json` | Action entry and the scope `app-settings:objects:read` |

Manifest entry (fragment):

```json
{
  "app": {
    "hidden": true,
    "actions": [
      {
        "name": "create-ticket",
        "title": "Create ticket",
        "description": "Create a ticket in the ticket system",
        "expressionValidation": { "priority": { "pattern": "low|high" } }
      }
    ]
  }
}
```

- `name`, `title` and `description` are required. `title` and `description` prefill the new task, so keep them short.
- Actions are deployed when their file exists, even without a manifest entry.
- `hidden: true` removes the app from the launcher. Use it only for apps without their own UI.
- `stateful` and `build` in an action entry are deprecated.
- Workflows refer to the action as `<app-id>:<action-name>`. Never rename it.
- An action and an app function cannot share a name.
- If your app has no connection, delete the generated schema and mock data.

## Action function

Export a default async function. dt-app wraps it with a runner that collects logs and turns errors into a failed task.

```ts
// actions/create-ticket.action.ts
import { UnsuccessfulActionError, userLogger } from '@dynatrace-sdk/automation-action-utils/actions';
import { appSettingsObjectsClient } from '@dynatrace-sdk/client-app-settings-v2';

interface CreateTicketInput {
  connectionId: string;
  title: string;
  priority: 'low' | 'high';
}

function parseInput(payload: unknown): CreateTicketInput {
  const input = (payload ?? {}) as Partial<Record<keyof CreateTicketInput, unknown>>;
  if (typeof input.connectionId !== 'string' || !input.connectionId) {
    throw new UnsuccessfulActionError("Input field 'connectionId' is missing.");
  }
  if (typeof input.title !== 'string' || !input.title.trim() || input.title.length > 200) {
    throw new UnsuccessfulActionError("Input field 'title' must have 1 to 200 characters.");
  }
  const priority = input.priority ?? 'low'; // added later, so optional with a default
  if (priority !== 'low' && priority !== 'high') {
    throw new UnsuccessfulActionError("Input field 'priority' must be 'low' or 'high'.");
  }
  return { connectionId: input.connectionId, title: input.title.trim(), priority };
}

export default async (payload: unknown) => {
  const { connectionId, title, priority } = parseInput(payload);

  const connection = await appSettingsObjectsClient.getAppSettingsObjectByObjectId({ objectId: connectionId });
  const baseUrl: unknown = connection.value?.url;
  const token: unknown = connection.value?.token;
  if (typeof baseUrl !== 'string' || typeof token !== 'string') {
    throw new UnsuccessfulActionError('The connection has no URL or token.');
  }

  const url = `${baseUrl}/api/v1/tickets`;
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'authorization': `Bearer ${token}`, 'content-type': 'application/json' },
    body: JSON.stringify({ title, priority }),
    redirect: 'error', signal: AbortSignal.timeout(10_000),
  });
  if (!response.ok) {
    userLogger.error(`POST ${url} failed with HTTP ${response.status}`);
    throw new UnsuccessfulActionError(`Ticket was not created: HTTP ${response.status}`);
  }

  const ticket = (await response.json()) as { id: string };
  userLogger.info(`Created ticket ${ticket.id}`);
  return { id: ticket.id, url: `${baseUrl}/tickets/${encodeURIComponent(ticket.id)}` };
};
```

| Element | Behavior |
| --- | --- |
| Return value | Task result, available as `{{ result("task_name").id }}` in later tasks |
| `throw new UnsuccessfulActionError(message)` | Expected failure. The task fails with this message. |
| Any other error | The task also fails, and the message is additionally logged to platform monitoring |
| `userLogger.debug`, `.info`, `.warn`, `.error` | Shown to the user in the execution log. The older name `logger` is deprecated. |
| `console.*` | Platform logs for you as the developer |

- On failure, log one block that a user can copy to support: method, URL without query string and headers, status, error message.
- Never log `Authorization` headers, tokens or personal data in either channel.
- Always set a timeout. Aim for less than 5 seconds in total. The hard limit is 120 seconds. Faster actions allow more parallel executions.
- Do not retry `POST` requests yourself. The workflow author configures retries on the task.
- Keep the API logic in `shared/`, free of platform imports, so that you can test it alone.
- An action that calls Dynatrace services uses the normal SDK clients. The workflow's actor provides the permissions. No connection is needed.
- For workflow context, use `@dynatrace-sdk/automation-utils` (scope `automation:workflows:read`): `execution()`, `actionExecution()`, `result(taskName)`, `getExecutionLink()`, `getWorkflowLink()`. Do not add hidden input fields with hard-coded expressions.
- An action can stand anywhere in a workflow. Do not assume a trigger type or an earlier task.

## Validate input

The function is the only place that can enforce the input contract. Workflows can be created through the API or Terraform, and expressions resolve at runtime, so the widget may never run.

`expressionValidation` in the manifest adds a second line of defense. It checks the resolved value of an expression against a pattern before the action starts, and a violation fails the task. Use it when an input is code for another system, such as SQL or a Kubernetes manifest.

## Action widget

```tsx
// actions/create-ticket.widget.tsx
import React from 'react';
import {
  AutomationConnectionPicker,
  AutomationSelect,
  AutomationTextInput,
} from '@dynatrace/automation-action-components';
import type { ActionWidget } from '@dynatrace-sdk/automation-action-utils';
import { FormField, Label, Select } from '@dynatrace/strato-components/forms';
import { Flex } from '@dynatrace/strato-components/layouts';
import { Heading } from '@dynatrace/strato-components/typography';

interface CreateTicketInput {
  connectionId: string;
  title: string;
  priority: string; // 'low', 'high' or an expression
}

const CreateTicketWidget: ActionWidget<CreateTicketInput> = ({ value, onValueChanged }) => {
  const update = (change: Partial<CreateTicketInput>) => onValueChanged({ ...value, ...change });

  return (
    <Flex flexDirection="column" gap={24}>
      <Flex flexDirection="column" gap={8}>
        <Heading level={6}>Select or create a connection</Heading>
        <AutomationConnectionPicker
          connectionId={value.connectionId}
          schema="ticket-connection"
          onChange={(connectionId) => update({ connectionId })}
        />
      </Flex>
      <Flex flexDirection="column" gap={16}>
        <Heading level={6}>Provide ticket details</Heading>
        <FormField required>
          <Label>Title</Label>
          <AutomationTextInput value={value.title} onChange={(title) => update({ title })} />
        </FormField>
        <FormField>
          <Label>Priority</Label>
          <AutomationSelect
            value={value.priority ?? 'low'}
            onChange={(priority) => update({ priority: priority ?? undefined })}
          >
            <Select.Content>
              <Select.Option value="low">Low</Select.Option>
              <Select.Option value="high">High</Select.Option>
            </Select.Content>
          </AutomationSelect>
        </FormField>
      </Flex>
    </Flex>
  );
};

export default CreateTicketWidget;
```

- Type: `ActionWidget<T>` from `@dynatrace-sdk/automation-action-utils`.
- `value` is `Partial<T>`, because a new task has no input. Handle `undefined`.
- `onValueChanged` replaces the whole input. Always spread the previous value.
- dt-app wraps the widget in `AppRoot` and connects it to Workflows. Do not render it yourself.
- Any field can contain an expression string instead of its normal type. Type the widget state accordingly.

## Automation components

Import from `@dynatrace/automation-action-components`. Use them instead of the plain Strato inputs, because they support expressions, completion and previews.

| Component | Use for | Main props |
| --- | --- | --- |
| `AutomationConnectionPicker` | A connection | `connectionId`, `schema` (required), `onChange(connectionId)` (required), `placeholder` |
| `AutomationTextInput` | Single line of text | `value`, `onChange(value)`, `placeholder` |
| `AutomationNumberInput` | Number or expression | Props of `NumberInput`; `value` is `number`, `null` or an expression string |
| `AutomationSelect` | One or more options, also instead of radio, checkbox or switch | Props of `Select`; put options into `<Select.Content>` |
| `AutomationCodeEditor` | Multi-line code or JSON | `value` or `defaultValue` (not both), `onChange`, `language`, `size`, `fullHeight`, `placeholder` |

- `language` is one of `'json'`, `'js'`, `'jsx'`, `'ts'`, `'tsx'`, `'md'`, `'yaml'`, `'other'` (default).
- `containsExpressionOrStatement(value)` tells you whether a value is dynamic. Check it before you parse or look up a value.
- The docs omit `connectionId` from the picker's props. The dt-app template uses it.
- Long plain text without expressions can use the Strato `TextArea`.

## Widget design rules

1. Put the connection first, under the title "Select or create a connection". Leave it out if the action uses only Dynatrace services.
2. Group the remaining fields under titles such as "Provide ticket details". Add subgroups for long forms.
3. Name fields like the target system does.
4. Put help for one field in its hint. Put general help in the group description.
5. Place a help icon button in the top right corner of each group. It opens a menu with documentation links. Do not use a tooltip for links.
6. Lookups that need the connection, such as a list of projects, must be optional. The connection can be an expression, or the system can be offline. Catch the error, show a hint such as "Can't retrieve list of projects currently", and keep the field editable.
7. The widget helps with input. It must not block saving or replace validation in the function.
8. Do not build a "Run now" or "Test" button. Workflows offers this for each task.

## Connections

- The input contains only the connection's object ID. The function resolves URL and token at runtime.
- The schema needs `multiObject: true`, `ordered: false`, `ownerBasedAccessControl: true` and a `UNIQUE` constraint on `name`.
- The workflow's actor must have access to the connection. The person who selects it needs access too.
- Never use `adminAccess` or the scope `app-settings:objects:admin` in an action. Secrets stay masked, so the call fails at runtime.
- "Create new connection" and "Edit connection" in the picker open your app through the intents `create-connection` and `edit-connection`. Schema, intents and form are in [external-integrations](external-integrations.md#connections-for-workflows).
- In another app's widget, use the fully qualified schema ID, for example `app:dynatrace.slack:connection`.

## Evolve and deprecate

Existing workflows are not migrated when you deploy a new version.

| Change | Safe? |
| --- | --- |
| New optional input with a default in the function | Yes |
| New result property | Yes. Update the sample result. |
| New required input | No |
| Renamed, removed or retyped input or result property | No |
| Renamed action or schema | No |

For a breaking change, add a new action. In the old one, prefix the title with "(Deprecated)" and show a warning message in the widget that names the replacement.

The sample result must have the exact shape of a real result, without personal data or secrets. Authors use it to write expressions.

## Test an action

| Level | How |
| --- | --- |
| Logic | Unit tests of `shared/` code |
| Function | Import the default export, mock `fetch`, check the result and the thrown errors. The generated `test-utils.ts` has a `buildMockedFetchResponse` helper that satisfies the SDK clients. |
| Widget | Render it with `value` and a mocked `onValueChanged`. Test your logic, not Strato. |
| Widget in context | `npx dt-app dev` prints a dev-helper link: `https://abc12345.apps.dynatrace.com/ui/apps/dynatrace.automations/dev-helper?src=<widget-url>`. Add `&initialValue=<URI-encoded JSON>` for existing input. |
| End to end | Deploy, then create and run a workflow through the automation client |

The generated tests use Jest. Link both configs in the root (fragment):

```js
// jest.config.js
module.exports = {
  projects: ['<rootDir>/actions/jest.action.config.js', '<rootDir>/actions/jest.widget.config.js'],
};
```

- In browser tests, the dev-helper renders the widget in `iframe#widget` and stores its state in `localStorage` under `dev-helper-widget-state`. Compare that JSON with the input you expect.
- Text inputs have `data-testid="base-code-editor-content"`.
- End-to-end workflows use the installed version of the action. Deploy first, and create the connection objects.
- To test an expected failure, add a task with a condition on the failed state of the action.
- Use expressions only in end-to-end tests. Everywhere else the function gets plain values.

## Workflow intents

Send an intent to open Workflows with a prefilled draft. The user reviews and saves it, so your app needs no automation scope.

```tsx
// ui/app/components/AutomateReportButton.tsx
import React from 'react';
import { getAppId } from '@dynatrace-sdk/app-environment';
import { sendIntent } from '@dynatrace-sdk/navigation';
import { Button } from '@dynatrace/strato-components/buttons';

export const AutomateReportButton = () => {
  const automate = () => {
    const script = [
      'export default async function () {',
      `  const response = await fetch('/apps/${getAppId()}/api/sync-tickets', { method: 'POST', body: '{}' });`,
      '  if (!response.ok) throw new Error(`sync-tickets failed: HTTP ${response.status}`);',
      '  return response.json();',
      '}',
    ].join('\n');
    sendIntent({
      title: 'Sync tickets every hour',
      tasks: {
        sync_tickets: {
          name: 'sync_tickets',
          action: 'dynatrace.automations:run-javascript',
          input: { script },
          position: { x: 0, y: 1 },
        },
      },
      trigger: { schedule: { trigger: { type: 'interval', intervalMinutes: 60 } } },
    });
  };
  return <Button onClick={automate}>Automate</Button>;
};
```

| Payload | Opens |
| --- | --- |
| `{ title, tasks, trigger? }` | New workflow. `title` and `tasks` are required. Without `trigger` it runs on demand. |
| `{ 'dt.query': '<DQL>' }` | New workflow with one Execute DQL Query task |
| `{ 'dt.code': '<source>' }` | New workflow with one Run JavaScript task |
| `{ workflowTemplateId: '<app-id>.<document-name>', inputs?: [{ targets, value }] }` | Wizard for a template document that your app ships |
| `{ metadata, workflow }` | Wizard for an inline template. Limited by the URL length, so prefer the ID. |
| `{ 'dynatrace.workflows.id': '<uuid>' }` | Existing workflow |
| `{ 'dt.searchQuery': { search?, owner?, triggerType? } }` | Workflow list. `triggerType` is `Manual`, `Schedule` or `Event`. |

A task has `name`, `action`, `input`, `position` and optional `predecessors`. The key in `tasks` equals `name`. `position.y` starts at 1.

Triggers (fragments):

```json
[
  { "schedule": { "trigger": { "type": "cron", "cron": "0 * * * *" } } },
  { "schedule": { "trigger": { "type": "interval", "intervalMinutes": 30 } } },
  { "schedule": { "trigger": { "type": "time", "time": "09:00" } } },
  { "eventTrigger": { "triggerConfiguration": { "type": "event", "value": { "query": "event.type == \"my.event\"" } } } },
  {
    "eventTrigger": {
      "triggerConfiguration": {
        "type": "davis-problem",
        "value": { "categories": { "availability": true, "error": true, "slowdown": true } }
      }
    }
  }
]
```

A template declares its required connections in `metadata.inputs` as `{ "type": "connection", "schema": "app:<app-id>:<schema-id>", "targets": ["tasks.<task>.<input>"] }`, and its required apps in `metadata.dependencies.apps`. The wizard always sets the connection fields, whatever `inputs` contains. General intent rules are in [intents](intents.md).

## Automation client

`@dynatrace-sdk/client-automation` manages workflows and executions. Scopes: `automation:workflows:read`, `automation:workflows:write` (create, change, delete), `automation:workflows:run`.

```ts
// ui/app/api/run-workflow.ts
import { executionsClient, workflowsClient, type Execution } from '@dynatrace-sdk/client-automation';

const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

export async function createHourlyWorkflow(appId: string): Promise<string> {
  const workflow = await workflowsClient.createWorkflow({
    body: {
      title: 'Create ticket for errors',
      tasks: {
        create_ticket: {
          name: 'create_ticket',
          action: `${appId}:create-ticket`,
          input: { connectionId: '<connection-object-id>', title: 'Hourly check' },
          position: { x: 0, y: 1 },
          retry: { count: 2, delay: 30 },
          timeout: 300,
        },
      },
      trigger: { schedule: { trigger: { type: 'interval', intervalMinutes: 60 }, isActive: true } },
    },
  });
  return workflow.id;
}

export async function runAndWait(workflowId: string, timeoutMs = 120_000): Promise<Execution> {
  const deadline = Date.now() + timeoutMs;
  let execution = await workflowsClient.runWorkflow({
    id: workflowId,
    body: { uniqueQualifier: crypto.randomUUID() },
  });
  while (execution.state === 'RUNNING') {
    if (Date.now() > deadline) throw new Error('The workflow is still running.');
    await sleep(3000);
    execution = await executionsClient.getExecution({ id: execution.id });
  }
  return execution;
}
```

- States: `RUNNING`, `PAUSED`, `SUCCESS`, `ERROR`, `CANCELLED`, `UNKNOWN`. The docs' end-to-end sample uses `ExecutionState.Idle`, which does not exist in version 8.10.0. The enums are deprecated, so use the literal values.
- `uniqueQualifier` makes starting idempotent: the same value never starts a second execution.
- Task conditions use `SUCCESS`, `ERROR`, `ANY`, `OK`, `NOK`. A task times out after 3600 seconds by default.
- `hourlyExecutionLimit` defaults to 1000 executions per workflow.
- Event triggers: `onProblemClose` is deprecated. Use `triggerOn: 'open' | 'open-and-close' | 'close'`.
- Read results with `executionsClient.getTaskExecutionResult({ executionId, id: '<task-name>' })` and logs with `getTaskExecutionLog`.
- `adminAccess: true` needs `automation:workflows:admin`.
- New workflows are private to the user by default (`isPrivate: true`).
- Prefer an intent for workflows that a user should review. All methods are in `sdk-api/client-automation.md`.

## Limits and mistakes

| Limit | Value |
| --- | --- |
| Runtime of an action | 120 seconds |
| Log size | 1 MB |
| Result plus logs | 6 MB. A larger response fails the task. |
| Everything else | Same as [app functions](app-functions.md#limits) |

| Mistake | Fix |
| --- | --- |
| Action trusts the widget's validation | Validate in the function |
| Strato `Select` or `TextInput` in the widget | Use the automation components, otherwise expressions do not work |
| `onValueChanged({ title })` | Spread `value`, otherwise the other fields are lost |
| Failure returned as a result object | Throw `UnsuccessfulActionError`, otherwise the task is green and retries do not start |
| Works for the author, fails when scheduled | The actor lacks access to the connection or a permission |
| `fetch` to the target system throws | Add the host to the [allowlist](external-integrations.md#allow-the-host) |

## Sources

- https://developer.dynatrace.com/develop/guides/workflows/ and its subpages
- https://developer.dynatrace.com/develop/reference/react-components/automation-action/ and its subpages
- https://developer.dynatrace.com/develop/platform-services/services/automation-engine/
- https://developer.dynatrace.com/develop/sdks/automation-utils/

Verified 2026-12-28 against dt-app 1.24.0, `@dynatrace-sdk/automation-action-utils` 0.45.0, `@dynatrace-sdk/client-automation` 8.10.0, `@dynatrace-sdk/automation-utils` 2.5.2, `@dynatrace-sdk/navigation` 2.3.2. `@dynatrace/automation-action-components` 6.8.1: the widget was type-checked, not run in Workflows.
