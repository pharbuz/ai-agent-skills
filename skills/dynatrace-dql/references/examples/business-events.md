# Business event (bizevents) query patterns

Use this file when you analyze business events with DQL: KPIs as single values, KPIs over time, value distributions, time between related events, office-hours filtering, per-entity balances, and missing-step detection.

**Environment-dependent:** `event.provider` and `event.type` values (`www.easytrade.com`, `com.easytrade.deposit`, ...) and payload fields (`amount`, `price`, `accountId`, `cardType`, `order_id`) come from the EasyTrade/ACME sample apps. Replace them with your own event schema; inspect it with `fetch bizevents | limit 10` or [`fieldsSnapshot`](../commands/data-source-commands.md#fieldssnapshot).

## Contents

- [Single-value KPI](#single-value-kpi)
- [KPI over time](#kpi-over-time)
- [Distribution in fixed-size buckets](#distribution-in-fixed-size-buckets)
- [Time elapsed between two related events](#time-elapsed-between-two-related-events)
- [Events during office hours](#events-during-office-hours)
- [Top accounts by balance decrease](#top-accounts-by-balance-decrease)
- [Missing steps in a process](#missing-steps-in-a-process)
- [Common mistakes](#common-mistakes)

## Single-value KPI

Goal: average trade dollar volume (amount x price) of buy events in the last 24 hours.

```dql
fetch bizevents, from:now()-24h, to:now()
| filter event.type == "com.easytrade.quick-buy" or event.type == "com.easytrade.long-buy"
| summarize dollar_volume = avg(amount * price)
```

- Aggregations accept expressions, so derived values need no extra `fieldsAdd`.
- For a provider-wide average that skips events without the field: `| filter event.provider == "www.easytrade.com" | filter isNotNull(price) | summarize avg(price)`.

## KPI over time

Goal: total sell dollar volume in 5-minute slots; daily deposit totals over 30 days.

```dql
fetch bizevents, from:now()-24h, to:now()
| filter event.type == "com.easytrade.nginx.quick-sell"
| makeTimeseries dollar_volume = sum(amount * price), interval: 5m
```

```dql
fetch bizevents, from: now()-30d, to: now()-1d
| filter event.type == "com.easytrade.deposit"
| makeTimeseries moneyTransfered = sum(amount), interval: 1d
```

- [`makeTimeseries`](../commands/aggregation-commands.md#maketimeseries) buckets records by `timestamp`; add `default: 0` inside the aggregation to get `0` instead of `null` for empty slots.
- The interval is rounded to a well-known value and the series is aligned, so the returned timeframe can be slightly wider than requested.

## Distribution in fixed-size buckets

Goal: number of trades per 2000-share bucket, with readable bucket labels.

```dql
fetch bizevents, from:now()-1d, to:now()
| filter event.provider == "www.easytrade.com"
| filter event.type == "com.easytrade.nginx.long-sell" or event.type == "com.easytrade.nginx.long-buy"
| summarize numberOfTrades = count(), by:{sharesAffected = bin(amount, 2000)}
| fields sharesAffected = concat(toString(toLong(sharesAffected) + 1), " - ", toString(toLong(sharesAffected + 2000))),
    numberOfTrades
| limit 10
```

- `bin(value, size)` rounds down to a multiple of `size`, producing a histogram key for `by:`.
- `toLong` turns the bucket key into an integer for the label; `concat` accepts numbers and strings, so the `toString` calls only make the conversion explicit.

## Time elapsed between two related events

Goal: per account, the time from the first deposit to the first withdrawal in the last 30 days.

```dql
fetch bizevents, from:now()-30d, to:now()
| filter event.provider == "www.easytrade.com"
| filter event.type == "com.easytrade.deposit" or event.type == "com.easytrade.withdraw"
| fieldsAdd deposit_ts = if(event.type == "com.easytrade.deposit", timestamp)
| fieldsAdd withdraw_ts = if(event.type == "com.easytrade.withdraw", timestamp)
| summarize {first_deposit_ts = min(deposit_ts), first_withdraw_ts = min(withdraw_ts)}, by:{accountId}
| fieldsAdd elapsed = first_withdraw_ts - first_deposit_ts
| filter elapsed > duration(0, unit:"ns")
| fields accountId, seconds_deposit_to_withdraw = elapsed / 1s
```

- `if(cond, value)` without `else` yields `null` for other records, so each `*_ts` column only holds timestamps of one event type; aggregations ignore the nulls.
- `timestamp - timestamp` is a `duration`; `duration / duration` (here `/ 1s`) is a `double`, i.e. seconds.
- The filter drops accounts whose first withdrawal precedes their first deposit, and accounts missing either event (null comparison).

## Events during office hours

Goal: card transactions on weekdays between 6 AM and 5 PM.

```dql
fetch bizevents
| filter event.provider == "www.easytrade.com"
| filter isNotNull(cardType)
| fieldsAdd hour = getHour(timestamp), day_of_week = getDayOfWeek(timestamp)
| filterOut day_of_week == 6 or day_of_week == 7 // Saturday, Sunday
| filterOut hour <= 6 or hour >= 17
| fields accountId, event.type, amount, cardType
```

- `getDayOfWeek` returns a `long` (`1` = Monday ... `7` = Sunday), not a day name.
- Both `getHour` and `getDayOfWeek` accept an optional timezone argument; set it when the business operates in a different timezone than the data is evaluated in.

## Top accounts by balance decrease

Goal: five accounts with the largest net outflow (withdrawals minus deposits) in the last day.

```dql
fetch bizevents, from:now()-1d, to:now()
| filter event.provider == "www.easytrade.com"
| filter event.type == "com.easytrade.withdraw" or event.type == "com.easytrade.deposit"
| fieldsAdd amount_withdrawal = if(event.type == "com.easytrade.withdraw", amount, else: 0)
| fieldsAdd amount_deposit = if(event.type == "com.easytrade.deposit", amount, else: 0)
| summarize {total_withdrawals = sum(amount_withdrawal), total_deposits = sum(amount_deposit)}, by:{accountId}
| fieldsAdd balance_change = total_deposits - total_withdrawals
| filter balance_change < 0
| sort balance_change asc
| limit 5
```

- Conditional columns with `else: 0` let one `summarize` compute several per-type sums in a single pass.

## Missing steps in a process

Goal: find orders (placed in the last 24 hours) that did not go through all three steps: order confirmed, payment confirmed, order closed.

```dql
fetch bizevents, from:now()-24h, to:now()
| filter event.provider == "www.acme.com"
| summarize {A_place_order = countIf(event.type == "com.acme.order_confirmed"),
    B_payment_confirmed = countIf(event.type == "com.acme.payment_confirmed"),
    C_order_closed = countIf(event.type == "com.acme.close_order")}, by:{order_id}
| fieldsAdd fulfilled = (A_place_order == B_payment_confirmed and A_place_order == C_order_closed)
| filter A_place_order == 1
```

- One `countIf` per step, grouped by the correlation key, turns a funnel into one row per order.
- Add `| filter not fulfilled` to list only incomplete orders.

## Common mistakes

- `getDayOfWeek(timestamp) == "Sat"` -> compare with numbers: `== 6` (Saturday), `== 7` (Sunday).
- `sort x, direction:"descending"` -> `sort x desc`.
- Dividing a duration by `1000000000.0` to get seconds -> the result is still a `duration`; divide by a duration (`/ 1s`) to get a `double`.
- `sort timestamp desc` then `summarize takeFirst(ts)` to get the *first* event -> that returns the latest one; for earliest/latest timestamps use `min()`/`max()`, which do not depend on record order.
- `takeFirst` without a preceding `sort` -> non-deterministic, because `summarize` does not sort records.
