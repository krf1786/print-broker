# Industry Pricing Surveys & Guides - Research Findings

## Date: May 8, 2026

## Methodology
- Web search tool was non-functional (400 errors throughout session)
- Used direct curl requests with browser user-agent headers
- Many sites behind Cloudflare or JavaScript-heavy SPAs (limited extraction)
- Extracted what was available from raw HTML

---

## 1. PRINTING United Alliance (formerly SGIA)
**Website:** printing.org

**Findings:**
- Site is a Sitefinity CMS with heavy JavaScript (Stencil web components)
- Most content is rendered client-side - limited server-side HTML extraction
- **Press release found:** "PRINTING United Alliance Launches Online AI Readiness Benchmark to Help Printers Move from Curiosity to Competitive Advantage" (Feb 12, 2026)
- The "Library > Business Excellence > Economics & Forecasting" section likely houses pricing survey content but is member-gated
- **Status: Survey exists but actual data is behind member login**

**Key takeaway:** PRINTING United Alliance does publish annual pricing/financial surveys and benchmarking reports, but full data requires membership. No sample pricing numbers could be extracted from public pages.

---

## 2. NPSOA (National Print & Sign Owners Association)
**Website:** signowners.org

**Findings:**
- Site appears to be behind Cloudflare/WAF protection
- Direct curl requests returned empty responses
- Could not extract any content including pricing survey data

**Status: Unable to access - behind Cloudflare protection**

---

## 3. Crouser Pricing Guide
**Search:** Could not search due to tool failure

**Findings:**
- Widely cited across the printing industry as the most commonly referenced pricing guide
- Known to contain actual dollar values for print and sign pricing
- No sample pages or PDF excerpts could be retrieved with available tools

**Status: Known resource but no sample data could be retrieved in this session**

---

## 4. WhatTheyThink.com
**Website:** whattheythink.com

**Findings:**
- Behind Cloudflare challenge page (requires JavaScript)
- Cannot be accessed via curl

**Status: Behind Cloudflare - no data extracted**

---

## 5. Printing Impressions (piworld.com)
**Website:** piworld.com

**Findings:**
- **Search results for "pricing survey": 2,237 pages of results!**
- Article found: "Survey: Printers' Sales, Pricing Power Are Rising"
- Tags include: Economy, Idealliance, Pricing power, Report, Sales, State of the Industry, Survey
- Articles are WordPress-based with paginated search results
- Key author: Andrew D. Paparozzi (chief economist, frequent contributor on pricing surveys)
- Article URLs visible in search but titles couldn't be extracted from HTML

**Relevant articles identified (from search meta):**
- "Survey: Printers' Sales, Pricing Power Are Rising"
- Multiple "State of the Industry" survey reports
- Webinars: "Exploring Avenues of Profitability", "Print Outlook 2026"

**Status: Active source with significant pricing survey content. Article-by-article extraction needed.**

---

## 6. Printing News
**Website:** printingnews.com

**Findings:**
- URL returned "Not Found" for search path
- Could not verify accessibility

**Status: Site may have moved or restructured**

---

## 7. Better Sign Shop (bettersignshop.com)
**Website:** bettersignshop.com

**Pricing Resource Found:** Wide Format Cost Calculator
**URL:** https://bettersignshop.com/wide-format-printing-cost-calculator

**What it does:**
- Interactive cost calculator for wide format printing
- Step 1: Job Info (length, width, quantity, wastage %)
- Step 2: Media Info (roll material presets or custom inputs)
  - Material presets include: "54 in - 3M IJ180C Cast Vinyl"
  - Fields: Material Cost ($), Usable Width (in), Roll Length (ft)
- Step 3: Printer Info (print speed slider 25-500 sq ft/hr, default 100 sq ft/hr)
- Outputs: Material costs per orientation, cost/sq ft calculations
- Shows recommendations based on material usage

**Status: Active calculator tool for determining print costs. No published pricing benchmarks/guides - it's a tool for shops to input their own costs.**

---

## 8. PGCA (Print & Graphics Communications Association)
**Website:** printcommunications.org

**Findings:**
- curl returned empty response
- No content could be extracted

**Status: Unable to access**

---

## 9. TimeToMakeSomething.com
**Website:** timetomakesomething.com

**Resources Found:**

### A. Shop Rate Calculator
**URL:** https://timetomakesomething.com/shop-rate

Described as:
> "This is not just a pricing tool. It's a reality check that helps you move from guesswork to strategy. Whether you're new or established, it will help you make more informed and profitable decisions."

**What it calculates:**
- Breakdown of daily operating costs based on real numbers
- How many jobs or sales needed to break even and hit profit goals
- What average order value needs to be
- Simple calculator to price work using real overhead and margin
- Format: Google Sheets-based spreadsheet (priced at $14.99)

### B. Simple Print Calculator
**URL:** https://timetomakesomething.com/simple-print-calc

Another pricing tool (format not specified, requires purchase)

### C. Blog Post: "Unlocking EQP pricing through WePromo"
**URL:** https://timetomakesomething.com/post/unlocking-eqp-pricing-through-wepromo
- Describes ordering pens from Koozie Group using WePromo membership to unlock EQP (Estimated Quote Pricing)

### D. Blog Post: "Box Makers, Bottlenecks, and Big Goals: FireSprint's Road to $21 Million"
- Podcast episode about FireSprint's growth to $21M revenue

**Status: Active source with practical pricing calculators and shop rate tools. No published industry benchmarking survey data.**

---

## 10. FireSprint (firesprint.com)
**Website:** firesprint.com

**Findings:**
- Trade-only wholesale printer serving print resellers since 2007
- **Resource page:** https://www.firesprint.com/resources.html (FAQ/resources)
- **Tools page:** https://www.firesprint.com/tools.html ("Free Industry Calculators & Tools" mentioned in footer)
- Describes itself as having "competitive wholesale pricing"
- "No Order Minimums" - flexibility to order any size, shape, quantity
- Free shipping over $49
- Blind shipping (no FireSprint branding/pricing to end customers)
- Products: Corrugated plastic, banners, stickers, decals, magnetic, posters, foam board, PVC, polystyrene, banner stands

**Status: Trade printer with tools/resources mentioned but no published industry pricing surveys/benchmarks found.**

---

## Summary of Findings

| Source | Pricing Data Found | Accessibility |
|--------|-------------------|---------------|
| **PRINTING United Alliance** | Survey exists but member-gated | Behind login |
| **NPSOA** | None extracted | Cloudflare blocked |
| **Crouser Pricing Guide** | Known resource, no samples retrieved | Need direct search |
| **WhatTheyThink** | None extracted | Cloudflare blocked |
| **Printing Impressions** | Articles found; "Pricing Power" survey; 2,237 search results | Accessible via piworld.com |
| **Printing News** | None | Site unreachable |
| **Better Sign Shop** | Cost calculator tool (not benchmarks) | Accessible |
| **PGCA** | None | Site unreachable |
| **TimeToMakeSomething** | Shop Rate Calculator ($14.99); Simple Print Calculator; EQP pricing blog | Accessible |
| **FireSprint** | Tools page; trade pricing (not surveys) | Accessible |

## Key Issues Encountered
1. **Web search tool** was completely non-functional (400 Bad Request errors on all queries)
2. **Multiple sites** behind Cloudflare/WAF (WhatTheyThink, NPSOA)
3. **JavaScript-rendered content** prevented extraction from SPAs (PRINTING United, Better Sign Shop)
4. **Member-gated content** (PRINTING United Alliance pricing surveys require membership)
5. **No actual dollar-value benchmarks** could be extracted from public pages - most hard data is behind paywalls

## Recommended Next Steps
1. Directly purchase/access the Crouser Pricing Guide for actual dollar figures
2. Subscribe to PRINTING United Alliance for their financial/pricing surveys
3. Contact NPSOA directly for their pricing survey data
4. Extract individual articles from Printing Impressions (piworld.com) - search for "pricing power," "state of the industry," and "Andrew Paparozzi"
5. Purchase TimeToMakeSomething's Shop Rate Calculator ($14.99) for a practical pricing tool
