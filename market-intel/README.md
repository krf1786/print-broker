# Competitor & Industry Pricing Report

## Three-Prong Research Initiative — May 8, 2026

### Research Streams:
1. Trade printer pricing (GorillaPrinting, 4over4, PrintLeaf, Vistaprint, PrintPlace, Summit)
2. Sign shop pricing methodologies (Reddit r/CommercialPrinting, r/signshop)
3. Broker margin standards (Reddit practitioner discussions)

Full reports: `trade-printer-pricing.md`, `industry-pricing-methodologies.md`, `broker-margin-standards.md`

---

## 1. Trade Printer Pricing (Actual Scraped Data)

### GorillaPrinting.com (Brooklyn) — Best Data
| Item | Price |
|---|---|
| Foamcore (base configured) | $190-195/unit |
| Double-sided surcharge | +50% |
| Same-day rush | +100% |
| E-mail proof | +$10 flat |
| Setup fee | None explicit |

### Printleaf (NYC)
- Foam core 24×36: **$99** (qty 1, front only)
- Prices are AJAX-calculated; exact volume pricing not extractable
- Same-day turnaround included (order by 12pm)

### Summary: What Competitors Actually Charge

| Company | Foam Core 24×36 | Sintra/PVC | Acrylic | Dbl-Sided |
|---|---|---|---|---|
| Printleaf (NYC) | $99 | $40 | $59.50 | N/A (configured) |
| Gorilla Printing (BK) | $190-195 | N/A | $190 | +50% |
| Vistaprint | $25-100 (range) | $25-100 | $22.50-150 | N/A |
| SignsNY | $550-600 (larger) | — | — | N/A |

**Key issue:** All major trade printers (4over4, PrintPlace, PrintLeaf) use JavaScript calculators that require interactive configuration to get exact prices. Static scraping only captures baseline/"from $" prices.

---

## 2. Sign Shop Pricing Methodologies (From Practitioners)

### 7 Distinct Formulas Found

**A) Cost-Plus Tiered** (most common for flyers/small format)
```
1-10 qty: 4.0x cost  →  11-25: 3.0x  →  25-50: 2.5x  →  50-100: 2.25x  →  100+: 2.0x
```

**B) Shop Rate** (best for wide format)
```
Sell Price = ((Rate/hr / 60 × minutes) + COGS) / (1 - Target Margin)
```
- National baseline rate: $150/hr
- NYC metro: 1.15-1.25x = $172-$187/hr
- Target margin: 55-60% healthy, 30% floor

**C) Contribution Margin**
```
Sell Price = Variable Cost / (1 - Target CM)
  Normal: 50% CM (2x cost)
  Slow/startup: 25% CM (1.33x cost)
```

**D) Multiplier** (wide format specific)
```
Sell Price = Material Cost × 3
```
Covers ink, incidentals, machine time.

**E) RTR Print-Only (customer-supplied material)**
```
Market rate: $1.00-$2.50/sqft
Breakdown: ink $0.10-0.25/sqft + electricity $0.05-0.25/sqft + machine wear $0.35/sqft = ~$0.50/sqft cost
```

**F) Healthy Margins Reported**
- Target: 55-60% margin
- Good customers: 40-50%
- Volume floor: 30%
- Net margin at year-end: ~20%

**G) Volume Discounting**
- 11-50 units: 15% off base
- 51-200 units: 25% off
- 200+ units: 35-40% off

---

## 3. Broker Margin Standards

### By Job Size
| Job Value | Broker Markup | Effective Range |
|---|---|---|
| Under $500 | 40-100% (or $50 flat fee) | $50-$500 fee |
| $500-$2,000 | 30-50% | $150-$1,000 fee |
| $2,000-$10,000 | 20-35% | $400-$3,500 fee |
| $10,000+ | 15-25% | $1,500-$2,500+ |
| Signage + installation | 30-50% | Including coordination |

### Key Practitioner Quotes
- *"Typical margin should start at 2x"* — 100% markup on small jobs
- *"I don't have a set margin, that would screw me"* — job-dependent pricing
- *"Don't compete on price alone — compete on service, speed, reliability"*
- *"Margin depends on the job. You make money on the large projects."*
- *"If the printer has the same pricing for you as a walk-in customer, you're using the wrong printer"*

### The "Middle Bid" Strategy
> Customer gets 3 bids and picks the middle one. Don't be cheapest or most expensive.

### Broker Operational Standards
- **Blind shipping**: Standard requirement — vendor ships under broker's name
- **Proofs**: Broker reviews before client; prepress knowledge critical
- **Shipping**: Build into quote or pass through with small markup
- **Installation**: Biggest differentiator for NYC; mark up 15-25%

---

## 4. Synthesized Broker Pricing Framework

### Three-Layer Model

**Layer 1 — Cost** (vendor charges you)
```
= MaterialCost × 1.30 + BedPrice
```
(Your vendor's formula)

**Layer 2 — Wholesale/Broker Price** (recurring clients)
```
= VendorCost × 1.25 to 1.40
```
(25-40% markup — competitive, transparent)

**Layer 3 — Market Retail** (one-off direct customers)
```
= VendorCost × 2.0 to 2.5
```
(50-60% margin — matches industry targets)

### Volume Adjustments
| Qty | Off Retail | Effective Margin |
|---|---|---|
| 1-10 | Full retail | 50-60% |
| 11-50 | 15% off | 43-52% |
| 51-200 | 25% off | 34-43% |
| 200+ | 35-40% off | 20-30% (floor) |

### NYC Metro Adjustment
- Shop rate: 1.15-1.25x national baseline ($150 → $172-187/hr)
- Minimum job fee: $50-75
- Materials: +10-15% for delivery/logistics surcharges
- Same-day/rush: 25-50% premium
- Installation coordination: 15-25% add-on

---

## 5. Market Positioning

### Where You Fit
**Vendor's wholesale** → $37.50/unit for foam core 24×36
**Your sell price at 40%** → $52.50/unit (competitive with Printleaf's $99)
**Your sell price at 60%** → $60/unit

You can undercut Printleaf by ~40% while still making 60% margin. That's the sweet spot.

### Key Opportunity: The Transparency Gap
- Printleaf's cost to produce 24×36 foam core: ~$15-20 (material + print)
- Their sell price: $99
- Their margin: 80%+
- Your vendor's cost for same: ~$37.50 (at qty 50 with 6/sheet)
- Your sell at 60% margin: $60
- **You beat the market by 40% while keeping healthy margins**

### Recommended Initial Positioning
- Price 15-20% below Printleaf for identical specs
- Lead with "NYC metro — local broker, no walk-in overhead"
- Emphasize volume flexibility (no minimums like some shops)
- Build the relationship on reliability, then introduce value-added services

---

*Sources: GorillaPrinting.com, Printleaf.com, Reddit r/CommercialPrinting (10+ threads, 2017-2026), Reddit r/signshop, Vistaprint.com, SignsNY.com, PrintPlace.com*
