# Current Pricing Formula

**Source:** Vendor text conversation (2026-05-08)
**Status:** Active — verified against 1 example quote

## The Formula

```
Unit Price = (Material_Upcharge + Bed_Price + [Second_Side ? Bed_Price × 0.5 : 0])
             / Pieces_Per_Sheet
```

## Components

### Material Upcharge
> "My formula is typically the cost of the material + 30%."

Take wholesale material cost, add ~30%. Round to a clean number.

Example: $18 sheet → $25 upcharge ($18 × 1.3 = $23.40, rounded up)

### Bed Price
> "Then I establish a bed price. Basically the price I want to get for running the machine."

Fixed machine-run price per sheet. Typically **$200** as a baseline, but:
> "That changes dramatically based on the job and the client."

Higher bed price for complex/small jobs. Lower for high-volume repeats.

### Second Side
> "For the second side I typically use 50% of the bed price."

If double-sided, add 50% of the bed price.

### Pieces Per Sheet
How many pieces fit on one 96×48 sheet. Depends on layout/nesting.

### Quantity Effect
> "If I'm doing a qty of 50 of something great. But if I'm doing 1 or 2 then it doesn't make sense."

The formula works best at reasonable quantities (10-50+). Small qty (1-2) doesn't cover setup time.

## Verified Example

**Job:** 50 pieces, 24×36, 1/4" foam board, single-sided

| Input | Value |
|---|---|
| Wholesale sheet cost | $18.00 |
| Material upcharge (+30%) | $25.00 |
| Bed price (one side) | $200.00 |
| Pieces per sheet | 6 |
| **Unit price** | **$37.50** |

**Double-sided version:**
| Input | Value |
|---|---|
| Material upcharge | $25.00 |
| Bed price (side 1) | $200.00 |
| Bed price (side 2, 50%) | $100.00 |
| Pieces per sheet | 6 |
| **Unit price** | **$54.00** |

## Questions Still Open

- How does bed price scale for small qty (1-2)?
- Is there a minimum charge per job?
- How does this work with contour cutting add-ons?
- What about variable data?
