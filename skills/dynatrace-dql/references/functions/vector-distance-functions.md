# Vector distance functions

Use this file when you need to compare numeric arrays as vectors — typically embedding vectors — to find the records most similar to a given vector (lowest distance).

## Choosing between vector distance functions

| Function | Metric | Identical vectors | Typical use |
|---|---|---|---|
| `vectorL1Distance` | Taxicab (Manhattan): sum of absolute differences | `0` | Sum of per-dimension differences. |
| `vectorL2Distance` | Euclidean: straight-line distance | `0` | Sensitive to vector magnitude. |
| `vectorCosineDistance` | Cosine distance (angle-based) | `0` | Compares direction only, ignores magnitude. |
| `vectorInnerProductDistance` | Negative dot product | not `0` (e.g. `-5` for `[1, 2]`·`[1, 2]`) | More negative = more similar. |

For all four: lower = more similar, so `sort ... asc` and `limit` gives the nearest neighbors.

**Shared signature and behavior**
- Syntax: `functionName(firstExpression, secondExpression)`, both required `array` expressions.
- **Returns:** `double`. Returns `null` when the arrays differ in length or contain non-numeric elements. Integer and floating-point arrays give the same result.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| firstExpression | array | yes | | First vector. |
| secondExpression | array | yes | | Second vector. |

Shared example (append one of the functions):

```dql
data record(a = array(1, 1, 1), b = array(1, 2, 3)),
     record(a = array(1.0, 1.0, 1.0), b = array(1.0, 2.0, 3.0)),
     record(a = array(1, 2), b = array(1, 2)),
     record(a = array(1, 2), b = array(1, 2, 3)),
     record(a = array(1, 2), b = array(1, "foo"))
| fields a, b, vectorL2Distance(a, b)
```

| a | b | L1 | L2 | Cosine | InnerProduct |
|---|---|---|---|---|---|
| `[1, 1, 1]` | `[1, 2, 3]` | `3.00` | `2.24` | `0.07` | `-6.00` |
| `[1.00, 1.00, 1.00]` | `[1.00, 2.00, 3.00]` | `3.00` | `2.24` | `0.07` | `-6.00` |
| `[1, 2]` | `[1, 2]` | `0.00` | `0.00` | `0.00` | `-5.00` |
| `[1, 2]` | `[1, 2, 3]` | null | null | null | null |
| `[1, 2]` | `[1, "foo"]` | null | null | null | null |

## vectorL1Distance

Taxicab (L1) distance between two numeric arrays.

**Syntax**
```
vectorL1Distance(firstExpression, secondExpression)
```

**Returns:** `double`; `null` for arrays of different lengths or non-numeric arrays.

```dql
data record(a = array(1, 1, 1), b = array(1, 2, 3))
| fields a, b, vectorL1Distance(a, b)   // -> 3.00
```

## vectorL2Distance

Euclidean (L2) distance between two numeric arrays.

**Syntax**
```
vectorL2Distance(firstExpression, secondExpression)
```

**Returns:** `double`; `null` for arrays of different lengths or non-numeric arrays.

```dql
data record(a = array(1, 1, 1), b = array(1, 2, 3))
| fields a, b, vectorL2Distance(a, b)   // -> 2.24
```

## vectorCosineDistance

Cosine distance between two numeric arrays.

**Syntax**
```
vectorCosineDistance(firstExpression, secondExpression)
```

**Returns:** `double`; `null` for arrays of different lengths or non-numeric arrays.

```dql
data record(a = array(1, 1, 1), b = array(1, 2, 3))
| fields a, b, vectorCosineDistance(a, b)   // -> 0.07
```

## vectorInnerProductDistance

Negative dot product of two numeric arrays.

**Syntax**
```
vectorInnerProductDistance(firstExpression, secondExpression)
```

**Returns:** `double`; `null` for arrays of different lengths or non-numeric arrays.

**Notes:** the result is negative for positively aligned vectors and is not `0` for identical vectors; only relative ordering is meaningful.

```dql
data record(a = array(1, 1, 1), b = array(1, 2, 3))
| fields a, b, vectorInnerProductDistance(a, b)   // -> -6.00
```

## Common mistakes

- Comparing vectors of different dimensions -> the result is `null`; ensure both arrays have the same length.
- Arrays containing strings or other non-numeric values (e.g. embeddings stored as strings) -> `null`; convert elements to numbers first.
- Sorting by distance descending to find the most similar -> lower distance means more similar; sort ascending.
- Expecting `vectorInnerProductDistance` of identical vectors to be `0` -> it is the negative dot product (e.g. `-5.00` for `[1, 2]`).
- Comparing distances from different functions against one threshold -> each metric has its own scale.
