# Quote Form Directory — NYC/NJ Metro Sign & Print Shops

> **Purpose:** Kyle (print broker) needs to send identical RFQs to competitor shops and collect pricing for competitive benchmarks.
> **Last Updated:** 2026-05-08
> **Methodology:** Direct page scraping via curl + HTML analysis of quote/contact pages.

---

## Quick Reference: Quoting Method Summary

| # | Company | Quote Method | Trade-Friendly? | Form Captcha? |
|---|---------|-------------|-----------------|---------------|
| 1 | Signs NYC | Online Form (WPForms) | ✅ Wholesale division | No |
| 2 | Brooklyn Signs | Online Form (WPForms) | ✅ Mentions wholesale | reCAPTCHA v2 |
| 3 | Printing Mall | Online Form (WPForms) | ✅ TRADE ONLY | Tawk.to |
| 4 | Printleaf | Instant Online Pricing | ❌ Retail | N/A |
| 5 | Gorilla Printing | Online Form (Gravity) | ❌ Retail | No |
| 6 | Gogi Signs | Phone/Email Primary | ❌ Retail | N/A |
| 7 | All Print Resources | Online Form (Webflow) | ⚠️ Both | reCAPTCHA |
| 8 | Capital Signs NY | Contact Form 7 | ❌ Retail | Unknown |
| 9 | Thomas Group Printing | Online Form (Gravity) | ⚠️ Commercial | No |
| 10 | Digital City Printing | Email/Phone | Unknown | N/A |
| 11 | Daffodil Print | Online Form + Instant | ⚠️ Both | No |
| 12 | iPrint360 | Contact Form + Phone | ⚠️ Both | Unknown |
| 13 | NAPCO | Phone/Email Primary | ⚠️ Equipment supplier | N/A |
| 14 | Blue Parachute | Online Form (Gravity) | ⚠️ Both | Unknown |
| 15 | FASTSIGNS Manhattan | Online Form (Corporate) | ⚠️ Franchise | Unknown |
| 16 | 48 Hour Print | Online + Account Portal | ⚠️ Trade program | Unknown |
| 17 | Signs2Trade | **Site Down** | ✅ TRADE ONLY | N/A |

---

## Detailed Company Profiles

### 1. Signs NYC
- **Website:** https://signsny.com
- **Quote Form URL:** https://signsny.com/request-a-quote
- **Quote Method:** Online form (WPForms) — AJAX-submitted, no page reload
- **Form Fields Required:**
  - Full Name *
  - Email *
  - Phone *
  - Timeframe * (dropdown: Urgent 1-2 weeks, Short Term 1-3 months, Long Term 3+ months, Flexible)
  - Job Site Address (optional)
  - "Email Name File" (text field — unclear purpose)
  - Special Instructions * (textarea)
  - File Upload (drag & drop, up to 5 files, chunked upload)
- **Captcha:** None visible
- **Account Required:** No
- **Turnaround Claim:** Not explicitly stated; timeframe dropdown implies 1-2 week minimum
- **Trade/Wholesale:** ✅ **YES — Has dedicated wholesale division**
  - https://signsny.com/wholesale/
  - Wholesale sign making, wholesale printing, wholesale laser cutting
- **Phone:** +1-718-453-8300
- **Location:** 32 Grand St, New York, NY 10013
- **Live Chat:** Yes (LiveChat widget)
- **Notes:** Founded 1989. Licensed & insured. Serves all 5 boroughs. Has a "Wholesale" top-nav link. Best target for broker RFQs.

---

### 2. Brooklyn Signs
- **Website:** https://www.brooklynsigns.com
- **Quote Form URL:** https://www.brooklynsigns.com/request-a-quote
- **Quote Method:** Online form (WPForms) — multi-step layout
- **Form Fields Required:**
  - **Step 1 (Contact):** First Name *, Last Name *, Email *, Phone * (masked: 888-888-8888), Company (optional), Address (optional), City/State, ZIP
  - **Step 2 (Project):** Project Description (textarea)
  - **Step 3 (Files):** Conditional — checkbox "Have Any Files to Share with Us?" → reveals file upload (drag & drop, up to 10 files, chunked)
- **Captcha:** ✅ **reCAPTCHA v2** (sitekey: 6Lch0jYpAAAAABG1TI2s95ESfAy6pRYQ_tCuYTHu)
- **Account Required:** No
- **Turnaround Claim:** Not explicitly stated on form
- **Trade/Wholesale:** ⚠️ **Mentions "wholesale inquires"** in form description — broker-friendly
- **Phone:** 718-252-7575
- **Email:** info@brooklynsigns.com
- **Locations:** 6404 14th Avenue, Brooklyn NY + NJ warehouse
- **Notes:** Bilingual form (English/Spanish placeholders). Urgent support line available. Multi-step form is well-designed.

---

### 3. Printing Mall
- **Website:** https://printingmall.com
- **Quote Form URL:** https://printingmall.com/get-a-quote/ (also /contact/)
- **Quote Method:** Online form (WPForms) + Tawk.to live chat
- **Form Fields Required:** (from /contact/ page with WPForms)
  - Name, Email, Phone (standard WPForms contact fields)
- **Captcha:** Tawk.to chat widget (no traditional captcha visible)
- **Account Required:** No
- **Turnaround Claim:** Not explicitly stated
- **Trade/Wholesale:** ✅ **TRADE ONLY — "Direct-to-Dealer / Reseller Only"**
  - Tagline: "Wholesale Printing Services For Trade Professionals & Brokers"
  - NJ-based
- **Phone:** Not prominently displayed
- **Location:** New Jersey
- **Notes:** HIGH PRIORITY for Kyle — specifically built for brokers/resellers. Products page at /products/. Recently launched (2025).

---

### 4. Printleaf
- **Website:** https://printleaf.com
- **Quote Method:** **Instant online pricing platform** — no quote form needed
  - Product selection → instant pricing → order
- **Turnaround Claim:** "Next day production + $15 overnight shipping"
- **Trade/Wholesale:** ❌ Retail-focused
- **Notes:** Already in Kyle's benchmarks. Custom e-commerce platform. Digital storefront with product configurators.

---

### 5. Gorilla Printing
- **Website:** https://gorillaprinting.com
- **Quote Form URL:** https://gorillaprinting.com/custom-quote/
- **Quote Method:** Online form (Gravity Forms)
- **Form Fields Required:**
  - Gravity Forms — standard contact + project details + file upload
- **Captcha:** None visible
- **Account Required:** No
- **Turnaround Claim:** "Same Day Large Format Printing" on homepage; 10am-6pm M-F
- **Trade/Wholesale:** ❌ Retail-focused
- **Phone:** +1 888-494-6745
- **Email:** info@gorillaprinting.com
- **Location:** Grand Street, New York, NY 10013
- **Notes:** Also has WooCommerce product pages with instant pricing. Already in Kyle's benchmarks. 20+ years in business.

---

### 6. Gogi Signs
- **Website:** https://gogisigns.com
- **Quote Method:** **Phone/Email primary** — no visible online quote form
  - Site is Elementor-based with service pages
  - Contact via phone prominently displayed
- **Captcha:** N/A (no form)
- **Account Required:** N/A
- **Turnaround Claim:** Not explicitly stated
- **Trade/Wholesale:** ❌ Retail-focused
- **Phone:** 908-486-7000
- **Location:** Linden, NJ (originally Brooklyn, expanded to NJ)
- **Notes:** Full-service sign company — sign design, fabrication, installation, repair. Serves NJ and beyond. Over 20 years in business. For quotes, Kyle would need to call or email.

---

### 7. All Print Resources
- **Website:** https://www.allprintresources.com
- **Quote Form URL:** On homepage (#contact-section-anchor) — also /contact
- **Quote Method:** Online form (Webflow native form)
- **Form Fields Required:**
  - First Name *, Last Name *
  - Email *
  - Phone *
  - Company * (or "Self")
  - Most Convenient Location * (dropdown: NYC, Mountainside NJ, Edison NJ)
  - "What do you need?" * (textarea, max 5000 chars)
- **Captcha:** ✅ **reCAPTCHA** (sitekey: 6LczsMEqAAAAAL5u8JNAnm7piw0Zzw2afdV4Nyfn)
- **Account Required:** No
- **Turnaround Claim:** "Quick turnaround times" (testimonials mention <24hr for some jobs)
- **Trade/Wholesale:** ⚠️ Both — serves agencies, corporate clients, and individuals
- **Phones:** NJ: 201.994.0600 | NY: 212.361.2400
- **Email:** info@allprintresources.com
- **Locations:** 405 Lexington Ave, 9th Fl, NY 10174; 256 Sheffield St, Mountainside NJ; 400 Raritan Center Pkwy, Edison NJ
- **Live Chat:** Zoho SalesIQ
- **Notes:** Since 2005. Full commercial printer — offset, digital, large format, direct mail, promo products, web-to-print. Brand clients include Amex, eBay, Whole Foods, Macy's, Merck. Likely broker-friendly given service breadth. Has promo store at allprintresources.logomall.com.

---

### 8. Capital Signs NY
- **Website:** https://www.capitalsignsny.com
- **Quote Method:** Contact Form 7 (WordPress) + WooCommerce with account system
  - Has login/registration (Xoo-EL plugin for WooCommerce)
- **Form Fields Required:** Standard CF7 fields (name, email, subject, message)
- **Captcha:** Unknown (CF7 typically supports reCAPTCHA integration)
- **Account Required:** No (but WooCommerce registration available)
- **Turnaround Claim:** Not explicitly stated
- **Trade/Wholesale:** ❌ Retail-focused
- **Notes:** WooCommerce-based site with product categories. Has photo gallery. Custom theme (Creativo). Popup Maker integration. Less sophisticated than other entries.

---

### 9. Thomas Group Printing
- **Website:** https://thomasgroupprinting.com
- **Quote Form URL:** https://thomasgroupprinting.com/quote/
- **Quote Method:** Online form (Gravity Forms)
- **Form Fields Required:**
  - Gravity Forms — standard contact fields + file upload capability
  - AJAX-powered form submission (custom `send_quote_email` endpoint)
  - Also has `upload_files` and `send_starter_file_email` AJAX endpoints
- **Captcha:** None visible
- **Account Required:** No
- **Turnaround Claim:** Not explicitly stated on form
- **Trade/Wholesale:** ⚠️ Commercial — family-owned, 4th generation since 1912
- **Location:** Manhattan, NYC
- **Notes:** "Some things are best said in print." Well-established NYC printer with deep roots. Jetpack Forms + Gravity Forms. WooCommerce integration. Elementor-based. Likely open to broker relationships.

---

### 10. Digital City Printing
- **Website:** https://digitalcityprinting.com
- **Quote Method:** **Email/Phone primary** — WP Rocket site, content was JS-deferred
  - No obvious online quote form detected in accessible HTML
- **Captcha:** N/A
- **Account Required:** Unknown
- **Turnaround Claim:** Unknown
- **Trade/Wholesale:** Unknown — needs direct contact
- **Notes:** Limited data from scraping (WP Rocket deferred all JS). Further research needed. Kyle should call or email directly.

---

### 11. Daffodil Print
- **Website:** https://daffodilprint.com
- **Quote Form URL:** https://www.daffodilprint.com/quote_create.php (custom platform)
- **Quote Method:** **Both — online quote form + instant product pricing**
  - "Ask For Quote" link in header navigation
  - Product pages have instant pricing/ordering with quantity selectors
  - Same-day printing product pages with built-in ordering
- **Form Fields Required:** Custom quote creation platform (not WPForms/Gravity)
- **Captcha:** None visible
- **Account Required:** Optional (login available, "Guest Customer" default)
- **Turnaround Claim:** **Same-day printing** ("Less than 8 Hrs"), cut-off 4 PM EST
  - Also 3-5 business days for bulk orders
- **Trade/Wholesale:** ⚠️ Both — bulk/volume discounts available, retail storefront
- **Phones:** NYC: 212.871.4430 | Jersey City: 201.222.3393
- **Locations:** Jersey City + Midtown Manhattan (Times Square area)
- **Notes:** 16+ years in business. Massive product catalog (40+ same-day product categories). Custom e-commerce platform (not WordPress/WooCommerce). Has trade show/event focus. Bulk pricing on business cards, brochures, posters. Excellent for competitive benchmarking on same-day pricing.

---

### 12. iPrint360 (Intermedia Print Solutions)
- **Website:** https://iprint360.com
- **Quote Form URL:** https://www.iprint360.com/contact-us.html
- **Quote Method:** Contact form + phone
- **Form Fields Required:** Standard contact form (name, email, phone, message)
- **Captcha:** Unknown
- **Account Required:** No
- **Turnaround Claim:** Not explicitly stated
- **Trade/Wholesale:** ⚠️ Both — appears to serve businesses
- **Phones:** (609) 430-8460, (609) 430-8461
- **Emails:** info@iprint360.com, help@iprint360.com
- **Location:** 100 Overlook Center, Suite 200, FL 2, Princeton, NJ 08540
- **Notes:** Marketing and print solutions provider. Has mailing list signup. Site is less transparent about specific print products than other entries.

---

### 13. NAPCO (R.S. Knapp / Napco Copy Graphics)
- **Website:** https://napconet.com
- **Quote Method:** **Phone/Email primary** — Gravity Forms on site
  - More of an equipment sales + service company than a sign shop
- **Captcha:** None visible
- **Account Required:** No
- **Turnaround Claim:** "Fast turnaround" mentioned; "Most tri-state installs are scheduled quickly"
- **Trade/Wholesale:** ⚠️ B2B — sells HP wide-format printers, supplies, and printing services
- **Phone:** 1-201-438-1500
- **Email:** (available via schema)
- **Locations:** 1000 Wall St W, Lyndhurst, NJ 07071 + 3 other tri-state locations
- **Hours:** M-F 8:15 AM-5:00 PM
- **Notes:** **Different focus** — primarily sells/maintains HP PageWide, DesignJet, Canon, Epson printers for AEC firms. Also offers printing services (flyers, banners, business cards). 4.8★ rating. Less relevant for sign-specific competitive quotes but useful for equipment/supply pricing.

---

### 14. Blue Parachute
- **Website:** https://www.bluechute.com
- **Quote Form URL:** https://www.bluechute.com/quote-request-2/
- **Quote Method:** Online form (Gravity Forms)
- **Form Fields Required:** Gravity Forms — standard contact + project fields
- **Captcha:** Unknown (Gravity Forms supports multiple captcha options)
- **Account Required:** No
- **Turnaround Claim:** Not explicitly stated
- **Trade/Wholesale:** ⚠️ Both — serves sports printing, large format, promo products
- **Phone:** 732-767-1320
- **Location:** 402 Main St, Metuchen, NJ
- **Notes:** Focus on graphic design and printing. Services include large format, billboards, event signage, store signage, vehicle wraps, promo products. Has third-party storefronts (Promo Products, Large Format). "Call us today for a free quote." Good target for sign RFQs.

---

### 15. FASTSIGNS Manhattan (Penn Station)
- **Website:** https://www.fastsigns.com/manhattan-penn-station-ny
- **Quote Form URL:** https://www.fastsigns.com/manhattan-penn-station-ny/request-a-quote/
- **Quote Method:** Online form (corporate FASTSIGNS platform)
  - "Upload a File" and "Request a Quote" are separate links
  - Also has "Get Your Quote" estimate button
- **Form Fields Required:** FASTSIGNS corporate standard form — likely includes name, email, phone, project description, file upload
- **Captcha:** Unknown (corporate platform typically includes spam protection)
- **Account Required:** No
- **Turnaround Claim:** Not explicitly stated on location page
- **Trade/Wholesale:** ⚠️ Franchise — mostly retail but may work with brokers
- **Notes:** Part of national FASTSIGNS franchise network. Corporate platform may limit flexibility for broker RFQs. Has trade show displays section. Contact Us page available.

---

### 16. 48 Hour Print
- **Website:** https://www.48hourprint.com
- **Quote Method:** **Online e-commerce + account portal**
  - Instant pricing on product pages
  - Quote management at https://quotes.48hourprint.com
  - My Account required for quotes (LOGIN OR CREATE ACCOUNT)
  - Upload system at https://checkout.48hourprint.com/upload
- **Form Fields Required:** Account creation required for quotes (name, email, password)
- **Captcha:** Unknown (enterprise platform)
- **Account Required:** ✅ **YES** — quotes require login
- **Turnaround Claim:** 48 hours (brand promise)
- **Trade/Wholesale:** ⚠️ Trade program exists — large online printer with reseller options
- **Phone:** 800-844-0599 (24/7 chat also available via inContact)
- **Notes:** Large national online printer. Account-based system with quote management portal. 24/7 phone support. More sophisticated than local shops. Kyle may need to create an account to get trade pricing. "My Quotes" section in account dashboard.

---

### 17. Signs2Trade
- **Website:** https://signs2trade.com
- **Quote Method:** **⚠️ Site unreachable at time of research**
  - Server returned connection error
- **Trade/Wholesale:** ✅ **TRADE ONLY** (by name/positioning)
- **Notes:** Listed as trade-only in original brief. Site may be temporarily down or blocking automated access. Kyle should try accessing manually or contact via alternative channels. High priority if accessible — specifically built for trade.

---

## Recommended RFQ Strategy for Kyle

### Tier 1: Best for Broker RFQs (Trade-Friendly)
1. **Printing Mall** — Trade-only, built for resellers
2. **Signs NYC** — Has wholesale division, easy form
3. **Signs2Trade** — Trade-only (if accessible)
4. **Brooklyn Signs** — Mentions wholesale inquiries
5. **All Print Resources** — Commercial focus, serves agencies

### Tier 2: Good Competitive Benchmarks
6. **Gorilla Printing** — Already benchmarked, retail pricing
7. **Printleaf** — Already benchmarked, instant pricing
8. **Daffodil Print** — Same-day competitor, Jersey City + NYC
9. **48 Hour Print** — National online benchmark
10. **Thomas Group Printing** — Established NYC commercial printer

### Tier 3: Secondary Targets (Phone/Email)
11. **Gogi Signs** — NJ-based, phone/email quotes
12. **Blue Parachute** — NJ-based, Gravity Forms quote
13. **FASTSIGNS Manhattan** — Franchise, standard process
14. **iPrint360** — Princeton NJ, contact form
15. **Capital Signs NY** — Contact Form 7
16. **Digital City Printing** — Needs direct outreach
17. **NAPCO** — Equipment supplier, less relevant for sign quotes

---

## Form Field Comparison (for RFQ Preparation)

Kyle should prepare the following information for each RFQ:

| Field | Signs NYC | Brooklyn Signs | All Print | Thomas Group | Daffodil |
|-------|-----------|----------------|-----------|--------------|----------|
| Name | ✅ Required | ✅ Required | ✅ Required | ✅ Required | Varies |
| Email | ✅ Required | ✅ Required | ✅ Required | ✅ Required | Varies |
| Phone | ✅ Required | ✅ Required | ✅ Required | ✅ Required | Varies |
| Company | ❌ | Optional | ✅ Required | ✅ Required | Varies |
| Address | Optional | Optional | ❌ | ❌ | Varies |
| Timeframe | ✅ Required | ❌ | ❌ | ❌ | ❌ |
| File Upload | ✅ (5 files) | ✅ (10 files) | ❌ | ✅ | ✅ |
| Project Desc | ✅ Required | Optional | ✅ Required | ✅ Required | ✅ |
| Captcha | None | reCAPTCHA v2 | reCAPTCHA | None | None |

---

## Tech Stack Summary

| Company | Platform | Form Engine | Chat |
|---------|----------|-------------|------|
| Signs NYC | WordPress/Astra/Elementor | WPForms | LiveChat |
| Brooklyn Signs | WordPress/Astra/Elementor | WPForms | LiveChat |
| Printing Mall | WordPress/Hello Elementor | WPForms | Tawk.to |
| Printleaf | Custom platform | Custom | — |
| Gorilla Printing | WordPress/Salient | Gravity Forms | — |
| Gogi Signs | WordPress/Hello Elementor | — | — |
| All Print Resources | Webflow | Webflow Native | Zoho SalesIQ |
| Capital Signs NY | WordPress/Creativo | Contact Form 7 | — |
| Thomas Group Printing | WordPress/Elementor | Gravity Forms + Jetpack | — |
| Digital City Printing | WordPress | Unknown | — |
| Daffodil Print | Custom platform | Custom | — |
| iPrint360 | Custom | Custom | — |
| NAPCO | WordPress/WooCommerce | Gravity Forms | — |
| Blue Parachute | WordPress | Gravity Forms | — |
| FASTSIGNS | Corporate platform | Custom | — |
| 48 Hour Print | Custom/AngularJS | Custom + Account | inContact |
| Signs2Trade | Unknown | Unknown | — |
