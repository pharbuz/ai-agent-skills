# Hash functions

Use this file when computing checksums or hashes of strings in DQL (CRC32, MD5, SHA-1, SHA-256, SHA-512, xxHash32, xxHash64), e.g. to pseudonymize values or build stable keys.

All functions take one required `expression` of type `string` and return a `string`. No optional parameters are documented. Null-input behavior is not documented.

| Function | Syntax | Returns | Notes |
|---|---|---|---|
| hashCrc32 | `hashCrc32(expression)` | `string` | CRC32 checksum, rendered as a decimal number string. `"DQL is awesome!"` -> `"36481747"`. |
| hashMd5 | `hashMd5(expression)` | `string` | MD5, lowercase hex (32 chars). -> `"7079b75cde92a3cb0a58b6347ad7bf30"`. |
| hashSha1 | `hashSha1(expression)` | `string` | SHA-1, lowercase hex (40 chars). -> `"baed79aa71682fb2027cf134f5c1e21feb3a3aeb"`. |
| hashSha256 | `hashSha256(expression)` | `string` | SHA-256, lowercase hex (64 chars). -> `"bdb8d55616dbbbfa1769313b9545064a7f595f31ebf6670c92b96bc40a97068a"`. |
| hashSha512 | `hashSha512(expression)` | `string` | SHA-512, lowercase hex (128 chars). |
| hashXxHash32 | `hashXxHash32(expression)` | `string` | xxHash32, rendered as a decimal number string. -> `"1018219528"`. |
| hashXxHash64 | `hashXxHash64(expression)` | `string` | xxHash64, rendered as a decimal number string that can be negative. -> `"-458681598079680010"`. |

Example outputs are for the input `"DQL is awesome!"`.

```dql
data record(s = "DQL is awesome!")
| fieldsAdd crc = hashCrc32(s),
            md5 = hashMd5(s),
            sha256 = hashSha256(s),
            xx64 = hashXxHash64(s)
```

Pseudonymize a value before aggregating:

```dql
fetch logs
| fieldsAdd user_hash = hashSha256(user.name)
| summarize count(), by: {user_hash}
```
(field name `user.name` is illustrative.)

## Common mistakes

- Treating `hashCrc32` / `hashXxHash32` / `hashXxHash64` results as numbers -> they are `string`; convert explicitly (see [conversion-and-casting-functions.md](conversion-and-casting-functions.md)) before numeric comparison or bitwise operations.
- Hashing a non-string field directly -> the documented parameter type is `string`; convert first (e.g. `toString()`).
- Expecting a `binary` or uppercase-hex result -> MD5/SHA results are lowercase hex strings.
- Looking for "cryptographic functions" -> the page was renamed to "Hash functions"; the function names are unchanged.
