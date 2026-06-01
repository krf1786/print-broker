# Wide Format Signage Pricing Report

## Summary of Findings

Scraped 6 online trade printers for actual published pricing. Many use JavaScript-based dynamic pricing calculators that require interactive configuration to get exact prices. Below is what was extracted from each.

---

## 1. GorillaPrinting.com -- BEST DATA OBTAINED

**Product page:** https://gorillaprinting.com/foamcore/
**Platform:** WooCommerce + TM Extra Product Options (EPO)

### Material Options Found
- 3/16" White Foamcore (default base material)
- Dry Erase Foamcore (separate product)
- Reflective Foamcore (separate product)

### Sides & Surcharges
- Single Side: base price (default)
- Double Sided: +50% surcharge (data-rules="50", type="percentcurrenttotal")

### Turnaround & Surcharges
- Next Day: base price (default)
- Same Day: +100% surcharge (data-rules="100", type="percentcurrenttotal")

### Proof Options
- No proof, run as is: $0 (default)
- E-mail proof: +$10 flat fee

### Extracted Prices from Page
| Item | Price |
|------|-------|
| Base unit price (displayed) | $195.00 each |
| Alternate base price shown | $22.80 each |
| Alternate base price shown | $190.00 each |
| Per ft2 price | $40.32 / ft2 |
| Per ft2 price (variant) | $33.12 / ft2 |
| Per ft2 price (variant) | $48.96 / ft2 |

### Same-Day Posters page pricing
| Size | Price |
|------|-------|
| Base price | $36.00 each ($18.50 each in qty) |
| Various | $22.80 each |
| 25-pack | $213.12 for 25 |

### Volume Tiers
Not explicitly in HTML -- pricing is dynamically calculated by the TM EPO plugin based on quantity input. The base prices shown are per-unit.

### Setup Fees
No explicit setup fee found in the HTML. Proof fee is $10 if chosen.

### Shipping
Not shown in HTML (calculated at checkout).

---

## 2. SummitPrintingPro.com -- PLASTIC CARDS PRICE LIST

**Product page:** https://summitprintingpro.com/plastic-cards/price-list-cr80.html

### Product Types
- 20 mil White PVC Plastic Cards (3.375" x 2.125") -- CR80 standard
- Composite (Teslin) Laminated Cards
- PVC Plastic Cards

### Quantities with Price Tiers
- 100, 250, 500, 1,000, 2,000, 3,000, 4,000, 5,000, 7,500, 10,000
- Also: 20,000, 25,000, 30,000, 35,000, 40,000, 45,000, 50,000, 55,000, 100,000+

### Pricing Categories
- Full Color One Side
- Full Color Both Sides

### Optional Add-Ons
- Signature Panel
- Matte Writable Laminate
- Acrylic Laminate
- Thermal Laminate (1 side or both sides)
- Magnetic Stripe
- Variable Data (numbering, barcodes, names, PINs)
- Lanyard Punched Cards

### Key Info
- Prices include full color printing one or both sides
- Additional design files: $75 each (first included)
- Variable data pricing available for consecutive numbering, names, barcodes, etc.
- Actual dollar amounts not fully extractable due to JavaScript tabbed tables

### Setup Fees
Not explicitly listed. $75 additional per extra design version.

---

## 3. 4over4.com -- LIMITED DATA

**Product pages:** JS-rendered (Astro framework). Actual signage pages return 404 or show only "From $" prices.

### What was found
- Site uses client-side rendering (Astro islands framework)
- Product catalog shows "From $" prices only
- Foam core board signage URL appears to require login or JS configurator
- Prices visible in search snippets: $17.57, $76.88, $87.15, $170.42, $222.13, $690.88, $844.54, $1,037.97, $3,030.26 (likely for business cards and other products, not foam core)
- They have a "Pricing" page at /company/pricing
- Foam core signs presumably hidden behind their sign configurator

### Notes
- Real pricing requires creating an account or using their online designer
- No foam core specific prices could be extracted from static HTML

---

## 4. PrintLeaf.com -- LIMITED DATA

**Product page:** https://www.printleaf.com/same-day-foam-board-signs

### Platform
- Uses `AJAX_BASED_PRICE_CALCULATOR` system
- Prices calculated via JavaScript `hidden_total_price` field
- Yotpo reviews widget and Podium chat integrated

### What was found
- Product page loads but prices are dynamically calculated on the client side
- No static pricing visible in the HTML source
- They have a same-day foam board signs product offering

### Notes
- Would require browser automation to interact with the price calculator
- No setup fees or shipping costs extractable from static content

---

## 5. Vistaprint.com -- LIMITED DATA

**Product page:** https://www.vistaprint.com/signs-posters/foam-board-signs

### Platform
- Heavy JavaScript (Swan design system, price-platform bundle)
- Client-side rendered pricing

### Prices Found in HTML
| Item | Price |
|------|-------|
| Some products | $25 |
| Some products | $100 |
| Some products | $50 |
| Some products | $10 |

### Notes
- These appear to be for various products, not specifically 24x36 foam board
- Actual configured pricing requires browser interaction with their configurator
- Pricing is loaded dynamically via price-platform SystemJS module

---

## 6. PrintPlace.com -- LIMITED DATA

**Product page:** https://www.printplace.com/foam-board-signs

### Platform
- Heavy JavaScript with calculator API at calculator.printplace.com/v1/computePrice
- Uses Angular-based submodules for product configuration

### What was found
- Calculator API endpoint: https://calculator.printplace.com/v1/computePrice
- Calculator HTML: https://calc-html.printplace.com/get-calculator-html
- Calculator JS: https://calc-js.printplace.com/app-min.js
- Requires POST request with product options to compute price

### Notes
- Would need to reverse-engineer the calculator API payload
- No prices visible in static HTML

---

## Summary Table

| Printer | Foam Core 24x36 x10 | Sintra/PVC | Acrylic | Dbl-Sided % | Setup Fee | Shipping | Volume Tiers |
|---------|---------------------|------------|---------|-------------|-----------|----------|--------------|
| GorillaPrinting | ~$195 ea (base); dynamic calc | N/A in HTML | N/A | +50% | None explicit ($10 proof) | At checkout | Dynamic (qty input) |
| SummitPrintingPro | N/A (plastic cards only) | N/A | N/A | N/A | $75 extra design | N/A | 100-100,000+ |
| 4over4 | "From $" only; JS-rendered | JS-rendered | JS-rendered | N/A | N/A | N/A | N/A |
| PrintLeaf | JS-calculated | N/A | N/A | N/A | N/A | N/A | N/A |
| Vistaprint | $25-$100 range | N/A | N/A | N/A | N/A | N/A | N/A |
| PrintPlace | API-calculated | N/A | N/A | N/A | N/A | N/A | N/A |

## Issues Encountered

1. **JavaScript-heavy sites**: All 6 sites use client-side rendering for pricing. Static HTML scraping only captures "From $" placeholder prices.
2. **404 errors**: Some specific product URLs returned 404 (4over4 foam board pages, GorillaPrinting foam-core-signs).
3. **Web search disabled**: The web_search tool returned errors, preventing finding cached/archived price lists.
4. **Timeouts**: Browser tool timed out on initial navigation, limiting interactive scraping.
5. **Tabbed tables**: SummitPrintingPro uses JavaScript tabs to switch between price tables, requiring JS execution to extract actual dollar amounts.

## Recommended Next Steps

1. Use browser automation (Playwright/Puppeteer) to:
   - Configure exact jobs on each printer's configurator
   - Extract the live calculated prices
   - Navigate through size/quantity/material selectors
2. Hit PrintPlace calculator API directly with proper payload
3. Check Wayback Machine for cached price lists from 4over4
4. Login to 4over4 (trade printer) to access wholesale pricing
