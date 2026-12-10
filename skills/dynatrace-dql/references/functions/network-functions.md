# Network functions

Use this file when creating, validating, classifying, masking, matching (including CIDR ranges), or doing arithmetic on IP addresses in DQL.

## Contents

- [ip](#ip) | [ipIn](#ipin) | [ipIsLinkLocal](#ipislinklocal) | [ipIsLoopback](#ipisloopback) | [ipIsPrivate](#ipisprivate) | [ipIsPublic](#ipispublic)
- [ipMask](#ipmask) | [isIp](#isip) | [isIpV4](#isipv4) | [isIpV6](#isipv6)
- [IP address mathematical operations](#ip-address-mathematical-operations)
- [Common mistakes](#common-mistakes)

**Notes for all functions:**
- Unless stated otherwise, the input may be a `string` or an `ip` value. Related conversion: [`toIp`](conversion-and-casting-functions.md#toip).
- IPv6 values are displayed in a normalized, zero-padded form (e.g. `::1` -> `::0001`, `2001:0db8:0000:0000:0000:8a2e:0370:7334` -> `2001:0db8::8a2e:0370:7334`).
- Null-input behavior is not documented except where noted.

## ip
Creates an IP address value.

**Syntax**
```
ip(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Value to convert to an IP address. |

**Returns:** `ip`. `null` for an invalid address (e.g. `"317.0.0.1"`).

```dql
data record(value = "127.0.0.1"),
     record(value = "::1"),
     record(value = "317.0.0.1") // invalid IPv4
| fieldsAdd ip(value)   // -> 127.0.0.1, ::0001, null
```

## ipIn
Returns `true` if at least one IP address of the first argument is found in the following arguments; behaves like [`in()`](general-functions.md#in). Haystack entries may be CIDR ranges.

**Syntax**
```
ipIn(needle_expressions, haystack_expressions...)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| needle_expressions | string, ip, array of string expressions/IP addresses | yes | | Address(es) to look for. |
| haystack_expressions | string, ip, array of string expressions/ip addresses | yes | | Variable list of addresses or CIDR ranges to search in. |

**Returns:** `boolean`.

**Notes:**
- String and `ip` values can be mixed in needle and haystack.
- A CIDR range on the needle side does not match (see table).

| a (needle) | b (haystack) | `ipIn(a, b)` |
|---|---|---|
| `"127.0.0.1"` | `"127.0.0.1/8"` | `true` |
| `"127.0.0.1/8"` | `"127.0.0.1"` | `false` |
| `"127.0.0.1/8"` | `"127.0.0.1/16"` | `false` |
| `array("127.0.0.1", "10.0.0.1")` | `array("127.0.0.1/8", "10.0.0.2")` | `true` |

```dql
fetch logs
| filter ipIn(client.ip, "10.0.0.0/8", "192.168.0.0/16")
```
(field name `client.ip` is illustrative.)

## ipIsLinkLocal
Checks whether an IP address is link-local.

**Syntax**
```
ipIsLinkLocal(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Address to check. |

**Returns:** `boolean`. Examples: `169.254.0.0` -> `true`, `169.254.255.255` -> `true`, `169.255.0.0` -> `false`.

## ipIsLoopback
Checks whether an IP address is a loopback address.

**Syntax**
```
ipIsLoopback(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Address to check. |

**Returns:** `boolean`. Examples: `127.0.0.1` -> `true`, `::1` -> `true`, `10.0.0.1` -> `false`.

## ipIsPrivate
Checks whether an IP address is private.

**Syntax**
```
ipIsPrivate(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Address to check. |

**Returns:** `boolean`. Examples: `10.0.0.1` -> `true`, `172.16.1.1` -> `true`, `127.0.0.1` -> `false`, `::1` -> `false`, `1.2.3.4` -> `false`.

**Notes:**
- Loopback addresses are not reported as private.

## ipIsPublic
Checks whether an IP address is public.

**Syntax**
```
ipIsPublic(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Address to check. |

**Returns:** `boolean`. Examples: `1.2.3.4` -> `true`, `2001:0db8:0000:0000:0000:8a2e:0370:7334` -> `true`, `10.0.0.1` -> `false`, `::1` -> `false`.

## ipMask
Masks an IP address to the given number of leading bits; an optional separate bit count applies to IPv6 addresses.

**Syntax**
```
ipMask(expression, maskBits [, ipv6MaskBits])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Address to mask. |
| maskBits | not documented (integer in examples) | yes | | Number of leading bits to keep. |
| ipv6MaskBits | not documented (integer in examples) | no | not documented | Bits to keep for IPv6 addresses; passed as a named parameter. |

**Returns:** `ip`.

**Notes:**
- Without `ipv6MaskBits`, `maskBits` is also applied to IPv6 addresses (per the example below).

| a | `ipMask(a, 8)` | `ipMask(a, 16, ipv6MaskBits: 32)` |
|---|---|---|
| `127.1.2.3` | `127.0.0.0` | `127.1.0.0` |
| `2001:0db8:0000:0000:0000:8a2e:0370:7334` | `2000::0000` | `2001:0db8::0000` |

```dql
fetch logs
| summarize count(), by: {subnet = ipMask(client.ip, 24, ipv6MaskBits: 64)}
```
(field name `client.ip` is illustrative.)

## isIp
Checks whether an expression is (or produces) a valid IPv4 or IPv6 address.

**Syntax**
```
isIp(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Value to check. |

**Returns:** `boolean`. Examples: `"127.0.0.1"` -> `true`, `"127.0.0."` -> `false`, `toIp("2001:0db8:0000:0000:0000:8a2e:0370:7334")` -> `true`, `"2001:0db8:0000:0000:0000:8a2e:0370:"` -> `false`.

## isIpV4
Checks whether an expression is a valid IPv4 address.

**Syntax**
```
isIpV4(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Value to check. |

**Returns:** `boolean`. `true` for `"127.0.0.1"` and `toIp("127.0.0.1")`; `false` for IPv6 and malformed values.

## isIpV6
Checks whether an expression is a valid IPv6 address.

**Syntax**
```
isIpV6(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, ip address | yes | | Value to check. |

**Returns:** `boolean`. `true` for full or compressed IPv6 strings and IPv6 `ip` values; `false` for IPv4 and malformed values.

```dql
data record(a = "127.0.0.1"), record(a = "2001:0db8:0000:0000:0000:8a2e:0370:7334"), record(a = "127.0.0.")
| fieldsAdd isIp(a), isIpV4(a), isIpV6(a)
// -> (true, true, false), (true, false, true), (false, false, false)
```

## IP address mathematical operations
The `+` and `-` operators accept IP addresses:

- IP address + numeric
- IP address + IP address
- IP address - numeric
- IP address - IP address

The result is an `ip` value. The arithmetic operator type tables also list numeric + IP (long or double on the left) as producing `ip`; see [operators.md](../operators.md#arithmetic-operators).

```dql
data record(a = toIp("127.0.0.10"), b = toIp("10.0.0.1"))
| fieldsAdd a + b,   // -> 137.0.0.11
            a - b,   // -> 117.0.0.9
            a + 1,   // -> 127.0.0.11
            a - 1    // -> 127.0.0.9
```

**Notes:**
- Operate on `ip` values (use `toIp()` or `ip()`); string operands are not listed as supported for IP arithmetic.
- Overflow/underflow behavior is not documented.

## Common mistakes

- `filter client_ip ~ "10.0.*"` on an `ip`-typed field -> wildcard search never matches IP values; use `ipIn(client_ip, "10.0.0.0/8")`.
- `ipIn("10.0.0.0/8", ip)` (CIDR as needle) -> put the address first and the CIDR range(s) after: `ipIn(ip, "10.0.0.0/8")`.
- Assuming `ipIsPrivate` covers loopback -> `127.0.0.1` and `::1` return `false`; check `ipIsLoopback` separately.
- `"10.0.0.1" + 1` on a string -> convert first: `toIp("10.0.0.1") + 1`.
- Expecting `ip()` to fail the query on bad input -> it returns `null`; filter with `isIp()` first if needed.
- Using `ipMask(a, 24)` on mixed IPv4/IPv6 data expecting /24 only for IPv4 -> IPv6 also gets 24 bits; pass `ipv6MaskBits:` explicitly.
