# DQL use cases (official)

Use this file when you need a worked pattern for parsing semi-structured content (JSON, fixed-width prefixes, XML) and aggregating it, as shown in the official DQL use-case page.

**Environment-dependent:** the field names inside the parsed payloads (`payment_provider`, `kiosk`, the XML element names) come from the sample data. Replace them with the structure of your own records; check what exists with [`fieldsSnapshot`](../commands/data-source-commands.md#fieldssnapshot) or by inspecting a few records first.

## Parse JSON and compute per-category counts and shares

Goal: count transactions per payment provider in a JSON `content` field, and each provider's share of the total.

```dql
fetch logs
| parse content, "JSON:json"
| fields payment = json[payment_provider]
| summarize
    bank_card = countIf(payment == "bank_card"),
    bank_cardPerc = toDouble(countIf(payment == "bank_card")) / toDouble(count()),
    paypal = countIf(payment == "paypal"),
    paypalPerc = toDouble(countIf(payment == "paypal")) / toDouble(count()),
    unpaid_booking = countIf(payment == "unpaid_booking"),
    unpaid_bookingPerc = toDouble(countIf(payment == "unpaid_booking")) / toDouble(count()),
    total = count()
```

- `parse content, "JSON:json"` uses a DPL `JSON` matcher and exports a record named `json`; fields are read with `json[payment_provider]`.
- `toDouble(...)` on both operands forces floating-point division; `long / long` would not give a fraction (result is ~0.2 per provider in the sample).
- For an open-ended list of categories, prefer `summarize count(), by:{payment}` instead of one `countIf` per value.

## Extract the first n characters of a field

Goal: take the 3-character location prefix from a kiosk ID such as `LAOBAUA729`.

```dql
...
| parse kiosk, "DATA{3}:kioskLoc"
| fields kiosk, kioskLoc
// LAOBAUA729 -> kioskLoc = "LAO"
```

- `DATA{3}` is a DPL matcher with a fixed quantifier: exactly three characters, exported as `kioskLoc`.
- `parse` can target any string field, not only `content`.

## Extract values from an XML log entry

Goal: pull attributes and child elements out of an XML record written by an API gateway, for example:

```xml
<log-entry serial='1467' domain='bca_icas_soa'>
   <object>example-Firewall</object>
   <transaction>6187</transaction>
   <code>0x01130007</code>
   <message>Failed to establish backend connection</message>
</log-entry>
```

```dql
...
| parse content, "XML(excludeRoot=true):xml"
| fields domain = xml[`@domain`],
         serial = toLong(xml[`@serial`]),
         object = xml[object],
         transaction = xml[transaction],
         code = xml[code]
// -> domain = bca_icas_soa, serial = 1467, object = example-Firewall, transaction = 6187, code = 0x01130007
```

- `XML(excludeRoot=true)` drops the root element (`log-entry`) so children are addressed directly as `xml[object]`.
- XML attributes become keys prefixed with `@`; the `@` is not a valid identifier character, so wrap the key in backticks: ``xml[`@domain`]``.
- Parsed values are strings; cast with `toLong`, `toDouble`, etc. when you need numbers.

## Investigate security incidents in Kubernetes audit logs

The official page lists this use case (analyzing unauthorized requests in Kubernetes audit logs) without a query. For security-data query patterns see [security-events.md](security-events.md).

## Common mistakes

- Dividing two `countIf`/`count` results directly -> integer division; wrap operands in `toDouble()`.
- `xml[@domain]` -> ``xml[`@domain`]`` (backticks around keys with special characters).
- Using a parsed value as a number without casting -> cast with `toLong`/`toDouble` first.
- Parsing all records before filtering -> add a `filter` (e.g. on log source or entity) before `parse` to reduce scanned data.
