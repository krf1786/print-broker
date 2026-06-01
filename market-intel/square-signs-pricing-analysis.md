# Square Signs — Pricing Engine Analysis

**Reverse-engineered from production data** • May 20, 2026
**Source:** `squaresigns.com` JSON-LD product data and API endpoints

---

## The Core Formula

Every product on Square Signs follows a **linear two-parameter model:**

```
Price = Base + Rate × Area(sq ft)
```

- **Base** = setup cost (artwork, file processing, machine setup, overhead)
- **Rate** = per-sq-ft cost (substrate, ink, finishing, labor)
- **Area** = width × height in inches ÷ 144

---

## Product-Specific Parameters

| Product | Base ($) | Rate ($/sqft) |
|---|---|---|
| Vinyl Banner (1-sided) | $11.58 | $2.473 |
| Vinyl Banner (2-sided) | $22.91 | $4.875 |
| Foam Board | $10.01 | $5.004 |
| Dibond (White Aluminum) | $12.99 | $10.615 |
| Coroplast | $3.91 | $4.822 |

## Poster Material Multipliers

At 24×36 (6 sqft), all poster materials share the same base. Price is purely area × material rate.

| Material | 24×36 Price | vs Base |
|---|---|---|
| Matte Photo Paper | $22.01 | 1.00× |
| Gloss Photo Poster | $33.83 | 1.54× |
| Foam Board | $40.03 | 1.82× |
| Adhesive Foam Board | $46.67 | 2.12× |
| PVC | $52.59 | 2.39× |
| Styrene | $55.44 | 2.52× |
| Dibond | $76.67 | 3.48× |

## Sample Calculations

| Item | Formula | Price |
|---|---|---|
| 4×6 Banner (24 sqft) | $11.58 + 24×$2.473 | **$70.93** |
| 8×4 Banner (32 sqft) | $11.58 + 32×$2.473 | **$90.72** |
| 24×36 Foam Board | $10.01 + 6×$5.004 | **$40.03** |
| 24×36 Dibond | $12.99 + 6×$10.615 | **$76.67** |
| 24×36 Coroplast | $3.91 + 6×$4.822 | **$32.85** |

---

## Key Insights

1. **No volume discounts.** Formula is strictly linear — ordering 100 of the same size costs 100× the single-unit price. No tier breaks found.

2. **Setup cost is real.** The Base ($3.91-$22.91 depending on product) is a fixed artwork/setup fee per order line item. Not absorbed or waived.

3. **Double-sided is ~2×.** Base nearly doubles ($11.58→$22.91) and rate doubles ($2.473→$4.875). Consistent 1.97-1.98× ratio across all sizes.

4. **Dibond pricing is aggressive.** At $10.62/sqft, they're under $100 for a 24×36. Artistic Group would need to beat ~$77 retail to compete.

5. **Tech stack.** React SPA + Tailwind CSS, .NET backend (api/v1/ endpoints), Cloudflare CDN, structured JSON-LD pricing data embedded in page HTML.

6. **Free shipping over $99.** 1-2 day handling, 1-3 day transit. Rates are slightly higher to absorb shipping costs.

---

## Company Info

- **Company:** Square Signs LLC, Burbank CA
- **Founded:** 2016 by Gevorg Hambardzumyan
- **Contact:** support@squaresigns.com • (844) 833-4455
- **Help:** help.squaresigns.com
- **Rating:** 4.9/5 (58 reviews)
- **Shipping:** Free over $99

---

## Plugin Implementation

See `plugins/square_signs.py` for the vendor plugin implementation matching the existing Jayson and Zak plugin structure.

The formula maps directly to the quoting engine:

```python
def calculate(width, height, material, qty=1, double_sided=False):
    sqft = (width * height) / 144
    params = MATERIAL_PARAMS[material]
    unit_price = params['base'] + params['rate'] * sqft
    return round(unit_price * qty, 2)
```

---

*Analysis by Sibylle • Oracle • May 2026*
