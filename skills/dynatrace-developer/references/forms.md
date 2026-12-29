# Forms

Answers: which form control to use, how to compose fields, how validation and messages work, and how to build a complete typed form with submit, loading, and error states. All components come from `@dynatrace/strato-components/forms`.

## Contents

- [Choose a control](#choose-a-control)
- [Field anatomy](#field-anatomy)
- [Control notes](#control-notes)
- [Validation](#validation)
- [Complete form](#complete-form)
- [Server errors](#server-errors)
- [React Hook Form](#react-hook-form)
- [Multi-step forms](#multi-step-forms)
- [Layout and buttons](#layout-and-buttons)
- [Text in forms](#text-in-forms)
- [Common mistakes](#common-mistakes)
- [Sources](#sources)

## Choose a control

| Input | Control | Notes |
| --- | --- | --- |
| Short text, email, URL | `TextInput` | `type`, `minLength`, `maxLength`, `pattern` |
| Long text | `TextArea` | `resize`, `rows` |
| Number | `NumberInputV2` | `NumberInput` is **Deprecated**: removal planned for the next major |
| New password or key | `PasswordInput` | Can be revealed |
| Stored secret that can only be replaced | `SecretInput` | `value={null}` = locked mask with a Replace action |
| Search text | `SearchInput` | Not for forms; `SearchInput.Stepper` uses Enter |
| One of up to 4 visible options | `RadioGroup` with `Radio` | Needs `name` |
| One or many from 3 or more options | `Select` | `multiple`, `clearable`, `Select.Filter` for long lists |
| Choose an option or create one | `Combobox` | Handle `onCreateOption` |
| Options that need descriptions or visuals | `SelectionCards` with `SelectionCard` | `heading`, `description` |
| Yes/no, applied on submit | `Checkbox` | Supports `'indeterminate'` |
| On/off, applied immediately | `Switch` | Not for values that need Save |
| View mode or compact filter, up to 5 | `ToggleButtonGroup` | Immediate effect, needs `name` |
| Date, time, or both | `DateTimePicker` | `type`, `precision`, `min`, `max` |
| Time range | `TimeframeSelector` from `/filters` | See `filters.md` |
| Code or DQL | `CodeEditor`, `DQLEditor` from `/editors` | See `content-and-overlays.md` |

For props see `strato-api/<Component>.md`.

## Field anatomy

- One `FormField` wraps exactly one control, its `Label`, and `FormFieldMessages`. It links their IDs automatically. If you set a custom `id` on the control, also set `htmlFor` on the `Label`.
- `required`, `disabled`, `readOnly`, and `ariaDisabled` belong on the `FormField`, so label and control agree. `controlId` is **Deprecated**: pass `id` to the control.
- `onChange` receives the **value**, not an event.
- `FormFieldMessages` without children shows the control's own messages. Without `FormFieldMessages`, users don't see why a field is invalid.
- `Hint` is **Deprecated**: use `<FormFieldMessages.Item variant="hint">`.
- Group related controls, for example a set of checkboxes, with `FieldSet` and `FieldSet.Legend`. `disabled` on the `FieldSet` applies to all children.

## Control notes

**Select**

- A single `Select` has the value `T | null`. With `multiple`, it is an array; type it as `<Select<Severity, true> multiple ...>`, and handle an empty selection from `clearable`: `onChange={(next) => set(next ?? [])}`.
- For long lists, put `<Select.Filter />` first in `Select.Content`. Set the placeholder on `Select.Trigger`.
- Options must be direct children of `Select.Content` or `Select.Group` for virtualization. For options that aren't plain text, set `textValue` so that filtering works.
- Object values are compared by reference. Use IDs as values and look up the object.
- For loading options, use `Select.Content loading`.

**Other controls**

- `NumberInputV2`: value `number | null`. `onChange` fires on typing as soon as the text is a valid number, and with `null` when the field is cleared. Run expensive work in `onBlur`. (One passage of the docs says that it fires only on blur; the migration guide and the implementation contradict it.) `min`, `max`, and `step` validate and are numbers, not strings. `step` is relative to `min`.
- `Checkbox` and `Switch`: the controlled prop is `value` (boolean), not `checked`. Their children are the label.
- `DateTimePicker`: `onChange` gives a time value object, `''` for invalid input, or `null` for empty. `min` and `max` accept ISO strings or expressions such as `now`.
- `Combobox`: when controlled, `onCreateOption` must add the option and set it as the value. Blur commits typed text.
- `SecretInput`: `onChange('')` fires when the user selects Replace. Send the secret only if the value isn't `null`, and never load stored secrets into the UI.

## Validation

Timing: don't show errors before the user had a chance to finish. Strato reveals messages after the first blur (after closing, for controls with an overlay) or on submit, and updates them immediately afterwards.

1. **Built-in constraints**: `required`, `minLength`, `maxLength`, `pattern`, `min`, `max`, `step`, `type`. Set the prop and add `<FormFieldMessages />`. Messages are translated.
2. **Custom rules**: compute the error during render and render it as an error item. It also blocks submission of a native form.
3. **Replace the text of a built-in message**: use the render function.

```tsx
// ui/app/components/EndpointField.tsx
import React from "react";
import { FormField, FormFieldMessages, Label, TextInput } from "@dynatrace/strato-components/forms";

type EndpointFieldProps = { value: string; onChange: (value: string) => void };

export const EndpointField = ({ value, onChange }: EndpointFieldProps) => {
  const customError =
    value !== "" && !value.startsWith("https://") ? "Use an address that starts with https://." : null;

  return (
    <FormField required>
      <Label>Endpoint</Label>
      <TextInput value={value} onChange={onChange} placeholder="Add endpoint" />
      <FormFieldMessages>
        {(messages, { showErrors, isValid }) => {
          if (customError) {
            return <FormFieldMessages.Item variant="error">{customError}</FormFieldMessages.Item>;
          }
          if (!showErrors || isValid) {
            return (
              <FormFieldMessages.Item variant="hint">
                Address that receives the events.
              </FormFieldMessages.Item>
            );
          }
          return messages.map((message, index) => (
            <FormFieldMessages.Item {...message} key={index} />
          ));
        }}
      </FormFieldMessages>
    </FormField>
  );
};
```

- `showErrors` means only that it's time to show errors, and it stays `true`. Always combine it with `isValid`. (The type comment for `isValid` describes the opposite; the documented usage is as above.)
- An error item follows the reveal timing. Add `showImmediately` when the error results from an explicit action, such as a rejected submit.
- To validate from code, use a `FormControlRef`: `ref.current?.validate()` and `ref.current?.focus?.()`.
- To mirror validity elsewhere, use `onValidityChange={({ errors }) => ...}` on the control.
- `_Form`, `_useForm`, `_createForm`, and `_fromZodSchema` are internal. Don't use them.

## Complete form

A native `<form>` handles submit on Enter and doesn't fire `submit` while a field is invalid; Strato then reveals the messages. Don't set `noValidate`, or you must do that yourself. Strato cancels the browser's `invalid` event, so the browser **doesn't** focus the first invalid field: `focusFirstInvalid` below does it.

```tsx
// ui/app/components/AlertRuleForm.tsx
import React, { useState, type SubmitEvent } from "react";
import { Button } from "@dynatrace/strato-components/buttons";
import { MessageContainer } from "@dynatrace/strato-components/content";
import {
  FieldSet,
  FormField,
  FormFieldMessages,
  Label,
  NumberInputV2,
  Radio,
  RadioGroup,
  Select,
  TextInput,
} from "@dynatrace/strato-components/forms";
import { Flex } from "@dynatrace/strato-components/layouts";

export type AlertRule = {
  name: string;
  metric: string;
  warning: number;
  critical: number;
  channel: "email" | "slack";
};

/** Values while editing: controls can be empty. */
type Draft = Omit<AlertRule, "metric" | "warning" | "critical"> & {
  metric: string | null;
  warning: number | null;
  critical: number | null;
};

const EMPTY: Draft = {
  name: "",
  metric: null,
  warning: null,
  critical: null,
  channel: "email",
};

type AlertRuleFormProps = {
  initialValue?: AlertRule;
  onSubmit: (rule: AlertRule) => Promise<void>;
  onCancel: () => void;
};

/** Runs before validation. Enter in a field also triggers a click on the submit button. */
function focusFirstInvalid(form: HTMLFormElement | null) {
  const controls = Array.from(form?.elements ?? []) as HTMLElement[];
  const index = controls.findIndex((el) => el.matches(":invalid:not(fieldset)"));
  // Select validates a hidden <select> that directly follows its visible input.
  const isHidden = controls[index]?.getAttribute("aria-hidden") === "true";
  const control = controls[isHidden ? index - 1 : index];
  control?.focus();
  control?.scrollIntoView({ block: "center" });
}

export const AlertRuleForm = ({ initialValue, onSubmit, onCancel }: AlertRuleFormProps) => {
  const [draft, setDraft] = useState<Draft>(initialValue ?? EMPTY);
  const [isSaving, setIsSaving] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);

  const set = <K extends keyof Draft>(key: K, value: Draft[K]) =>
    setDraft((prev) => ({ ...prev, [key]: value }));

  const thresholdError =
    draft.warning !== null && draft.critical !== null && draft.critical <= draft.warning
      ? "Use a value above the warning threshold."
      : null;

  const handleSubmit = async (event: SubmitEvent) => {
    event.preventDefault();
    const { metric, warning, critical } = draft;
    if (isSaving || thresholdError) return;
    if (metric === null || warning === null || critical === null) return;

    setIsSaving(true);
    setSaveFailed(false);
    try {
      await onSubmit({ ...draft, name: draft.name.trim(), metric, warning, critical });
    } catch {
      setSaveFailed(true);
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} style={{ maxWidth: 480 }}>
      <Flex flexDirection="column" gap={32}>
        <Flex flexDirection="column" gap={16}>
          <FormField required disabled={isSaving}>
            <Label>Name</Label>
            <TextInput
              value={draft.name}
              onChange={(value) => set("name", value)}
              placeholder="Add rule name"
              maxLength={100}
            />
            <FormFieldMessages />
          </FormField>

          <FormField required disabled={isSaving}>
            <Label>Metric</Label>
            <Select value={draft.metric} onChange={(value) => set("metric", value)}>
              <Select.Trigger placeholder="Select metric" />
              <Select.Content>
                <Select.Option value="dt.host.cpu.usage">CPU usage</Select.Option>
                <Select.Option value="dt.host.memory.usage">Memory usage</Select.Option>
              </Select.Content>
            </Select>
            <FormFieldMessages />
          </FormField>

          <FormField required disabled={isSaving}>
            <Label>Warning threshold</Label>
            <NumberInputV2
              value={draft.warning}
              onChange={(value) => set("warning", value)}
              min={0}
              max={100}
              placeholder="Add percentage"
            />
            <FormFieldMessages />
          </FormField>

          <FormField required disabled={isSaving}>
            <Label>Critical threshold</Label>
            <NumberInputV2
              value={draft.critical}
              onChange={(value) => set("critical", value)}
              min={0}
              max={100}
              placeholder="Add percentage"
            />
            <FormFieldMessages>
              {(messages) =>
                thresholdError ? (
                  <FormFieldMessages.Item variant="error">{thresholdError}</FormFieldMessages.Item>
                ) : (
                  messages.map((message, index) => (
                    <FormFieldMessages.Item {...message} key={index} />
                  ))
                )
              }
            </FormFieldMessages>
          </FormField>
        </Flex>

        <Flex flexDirection="column" gap={16}>
          <FieldSet disabled={isSaving}>
            <FieldSet.Legend>Notify by</FieldSet.Legend>
            <RadioGroup
              name="channel"
              value={draft.channel}
              onChange={(value) => set("channel", value === "slack" ? "slack" : "email")}
            >
              <Radio value="email">Email</Radio>
              <Radio value="slack">Slack</Radio>
            </RadioGroup>
          </FieldSet>
        </Flex>

        {saveFailed && (
          <MessageContainer variant="critical">
            <MessageContainer.Prefix />
            <MessageContainer.Title>Couldn't save the rule</MessageContainer.Title>
            <MessageContainer.Description>
              Your entries are still here. Check your connection and try again.
            </MessageContainer.Description>
          </MessageContainer>
        )}

        <Flex gap={8}>
          <Button
            type="submit"
            variant="accent"
            color="primary"
            loading={isSaving}
            onClick={(event) => focusFirstInvalid(event.currentTarget.closest("form"))}
          >
            Save
          </Button>
          <Button onClick={onCancel} disabled={isSaving}>
            Cancel
          </Button>
        </Flex>
      </Flex>
    </form>
  );
};
```

After success, the caller navigates away or shows a toast: `showToast({ type: "success", title: "Rule saved" })` from `/notifications`. Mask values that may be sensitive in session replay with `data-dtrum-mask`.

### Dynamic lists and blank values

- `required` accepts a value of spaces only. Trim it and check it in your own validation.
- For a list of inputs, give each item a stable ID (`crypto.randomUUID()`) and use it as `key`, not the index. Otherwise text and focus move to the wrong row after a removal.

## Server errors

- Validation errors for a field (`constraintViolations` in the error body): show them at that field with `<FormFieldMessages.Item variant="error" showImmediately>`. **Clear them when the user edits the field**, because an error item blocks the next submit.
- Everything else: a `MessageContainer` above the buttons. Keep the user's input.
- A 409 on an optimistic-locking version: tell the user that someone else changed the object and offer to reload. Don't overwrite silently.

## React Hook Form

The docs show React Hook Form for complex forms (many fields, dynamic lists, schema validation). It isn't part of the template: run `npm install react-hook-form`. This snippet follows the documented pattern but wasn't type-checked, because the package wasn't installed. Fragment:

```tsx
import { Controller, useForm } from "react-hook-form";

const { control, handleSubmit } = useForm({ defaultValues: { name: "" } });

<form noValidate onSubmit={handleSubmit(onSave)}>
  <Controller
    name="name"
    control={control}
    rules={{ required: "Add a name." }}
    render={({ field, fieldState: { error } }) => (
      <FormField required>
        <Label>Name</Label>
        <TextInput {...field} placeholder="Add name" />
        <FormFieldMessages>
          {error && <FormFieldMessages.Item variant="error">{error.message}</FormFieldMessages.Item>}
        </FormFieldMessages>
      </FormField>
    )}
  />
</form>;
```

Use `Controller`, not `register`: Strato controls pass values to `onChange`, not events.

## Multi-step forms

Use `createStepper` from `/navigation` when a flow has clear stages. Use a single form otherwise.

```tsx
// ui/app/components/MonitorWizard.tsx
import React from "react";
import { FormField, FormFieldMessages, Label, TextInput } from "@dynatrace/strato-components/forms";
import { createStepper, StepperRefusal } from "@dynatrace/strato-components/navigation";
import { Text } from "@dynatrace/strato-components/typography";

type Steps = {
  basics: { name: string };
  notification: Record<string, never>;
};

// Module level: inside a component, every render would create a new store.
const { Stepper, useStep } = createStepper<Steps>();

const BasicsStep = () => {
  const { status, setStatus } = useStep({ id: "basics", initialState: { name: "" } });
  return (
    <FormField required>
      <Label>Name</Label>
      <Stepper.Control name="name">
        {(field) => (
          <TextInput
            value={field.value ?? ""}
            onChange={(value) => {
              field.onChange(value);
              if (status?.validity === "invalid") setStatus({ validity: "valid", errors: [] });
            }}
            placeholder="Add monitor name"
          />
        )}
      </Stepper.Control>
      <FormFieldMessages />
    </FormField>
  );
};

export const MonitorWizard = ({ onCreate }: { onCreate: (steps: Steps) => void }) => (
  <Stepper onComplete={({ snapshot }) => onCreate(snapshot)}>
    <Stepper.Step
      id="basics"
      onNext={({ snapshot }) => {
        if (!snapshot.basics?.name.trim()) throw new StepperRefusal("Add a name.");
      }}
    >
      <Stepper.Title>Basics</Stepper.Title>
      <Stepper.ErrorMessage>Name is missing</Stepper.ErrorMessage>
      <Stepper.Content>
        <BasicsStep />
      </Stepper.Content>
    </Stepper.Step>
    <Stepper.Step id="notification" required={false}>
      <Stepper.Title>Notification</Stepper.Title>
      <Stepper.Content>
        <Text>Email goes to the default recipients.</Text>
      </Stepper.Content>
    </Stepper.Step>
  </Stepper>
);
```

- The `Stepper` doesn't validate. Throw `StepperRefusal` in `onNext` to keep the user on the step and mark it invalid. Clear the status when the user edits the value. `onNext` may be async.
- Slots (`Title`, `Hint`, `ErrorMessage`, `Content`) must be direct children of `Stepper.Step`. Fragments and wrapper components are ignored.

## Layout and buttons

- Single column, at most 480px wide. 16px between fields, 8px between checkboxes, 32px between groups and before the buttons.
- On a page: buttons left-aligned, main action first (`variant="accent"`). In a modal or wizard: right-aligned, main action last. One accent button per form.
- Don't disable the submit button because the form is invalid. Let users submit and show what's missing. While saving, use `loading` on the button and disable the fields. Ask for confirmation if leaving would discard entries.

## Text in forms

| Element | Rule | Example |
| --- | --- | --- |
| Label | 1 to 2 words, sentence case, no colon or period. The asterisk comes from `required` | Access key |
| Placeholder | "Add [subject]" or "[Verb] [subject]", no punctuation. Never essential information | Add access key |
| Hint | What users need to avoid an error. Period after sentences | Must have at least 16 characters. |
| Error | How to fix it, no blame | Use a value between 1 and 100. |
| Button | Specific verb | Save, Create, Delete |

## Common mistakes

- `onChange={(e) => set(e.target.value)}`: Strato passes the value.
- `Button` without `type="submit"` in a form: Strato buttons default to `type="button"`, so nothing is submitted.
- `undefined` as the empty value of a controlled `Select` or `NumberInputV2`: it switches the control to uncontrolled. Use `null`.

## Sources

- https://developer.dynatrace.com/design/components/forms/ (overview, usage, and accessibility pages of all controls; NumberInputV2 migration guide)
- https://developer.dynatrace.com/design/patterns/forms-validation/, /loading-saving/
- https://developer.dynatrace.com/design/components/navigation/Stepper/

Verified 2026-12-28 against `@dynatrace/strato-components` 3.20.1. The complete form was also exercised in jsdom.
