# Bitwise functions

Use this file when doing bit-level operations on `long` values in DQL: AND, OR, XOR, NOT, population count, and left/right shifts (e.g. decoding flag fields).

All functions operate on 64-bit `long` values and return `long`. Results wrap in two's complement (see shift examples). Null-input behavior is not documented.

| Function | Syntax | Returns | Notes |
|---|---|---|---|
| bitwiseAnd | `bitwiseAnd(long expression, long expression)` | `long` | Parameters `firstExpression`, `secondExpression`. `bitwiseAnd(12, 10)` -> `8`. |
| bitwiseCountOnes | `bitwiseCountOnes(long expression)` | `long` | Number of bits set to 1. `12` -> `2`, `-1` -> `64`, `9223372036854775807` -> `63`. |
| bitwiseNot | `bitwiseNot(long expression)` | `long` | Inverts all bits. `0` -> `-1`, `12` -> `-13`. |
| bitwiseShiftLeft | `bitwiseShiftLeft(long expression, long expression)` | `long` | Parameters `expression`, `numberOfBits`. `bitwiseShiftLeft(1, 2)` -> `4`; `9223372036854775807` shifted by 1 -> `-2` (overflow). |
| bitwiseShiftRight | `bitwiseShiftRight(long expression, long expression, ignoreSign: boolean)` | `long` | Parameters `expression`, `numberOfBits`, optional `ignoreSign`. See below. |
| bitwiseOr | `bitwiseOr(long expression, long expression)` | `long` | Parameters `firstExpression`, `secondExpression`. `bitwiseOr(12, 10)` -> `14`. |
| bitwiseXor | `bitwiseXor(long expression, long expression)` | `long` | Parameters `firstExpression`, `secondExpression`. `bitwiseXor(12, 10)` -> `6`. |

## bitwiseShiftRight
Shifts a `long` right by a number of bits.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | long | yes | | Value to shift. |
| numberOfBits | long | yes | | Number of bits to shift. |
| ignoreSign | boolean expression | no | not documented | `false`: sign bit is preserved (arithmetic shift, like Java `>>`). `true`: sign bit is treated like any other bit (logical shift, like Java `>>>`). |

| a | bits | `ignoreSign: false` | `ignoreSign: true` |
|---|---|---|---|
| `1` | `1` | `0` | `0` |
| `-9223372036854775808` | `1` | `-4611686018427387904` | `4611686018427387904` |
| `-1` | `2` | `-1` | `4611686018427387903` |

(The docs render large values rounded, e.g. `4,611,686,018,427,388,000`; the exact values follow from 64-bit arithmetic.)

```dql
data record(a = 0, b = 0), record(a = 1, b = 1), record(a = 12, b = 10)
| fieldsAdd band = bitwiseAnd(a, b),        // -> 0, 1, 8
            bor = bitwiseOr(a, b),          // -> 0, 1, 14
            bxor = bitwiseXor(a, b),        // -> 0, 0, 6
            ones = bitwiseCountOnes(a),    // -> 0, 1, 2
            shifted = bitwiseShiftRight(a, 1, ignoreSign: true)
```

Test a single flag bit:

```dql
data record(flags = 12)
| fieldsAdd bit2_set = bitwiseAnd(flags, bitwiseShiftLeft(1, 2)) != 0   // -> true
```

## Common mistakes

- Expecting `bitwiseShiftRight` on a negative value to fill with zeros -> pass `ignoreSign: true`; with `ignoreSign: false` the sign is kept (`-1` stays `-1`).
- Relying on a default for `ignoreSign` -> the default is not documented; set it explicitly.
- Assuming shifts saturate -> `bitwiseShiftLeft` overflows and wraps (`Long.MAX` << 1 -> `-2`, `Long.MIN` << 1 -> `0`).
- Passing hash strings (e.g. from `hashXxHash64`) or doubles -> the parameters are `long`; convert first.
- Looking for operators like `&`, `|`, `<<` -> no bitwise operators are listed in [operators.md](../operators.md); use the functions above (`xor` is a logical operator for booleans).
