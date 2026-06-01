#!/usr/bin/env python3
"""
Print Broker Quote Calculator v3 — Kyle's Print Broker (Jayson @ Artistic Group)

Interactive mode (no args): walks through material selection, dimensions, margin tier.
CLI mode: all arguments via flags. Supports --email for HTML output and --save for file export.

One-liners:
  python3 quote_calculator.py --cost 18 --width 24 --height 36 --qty 50 --double-sided
  python3 quote_calculator.py --material "Foam Core" --width 24 --height 36 --qty 10 --margin 35
  python3 quote_calculator.py --material "Acrylic" --width 12 --height 18 --qty 25 --nyc 1.15
  python3 quote_calculator.py --cost 75 --width 24 --height 36 --qty 50 --email --save

Vendor: Jayson @ Artistic Group (former coworker)
Bed price: variable per job, $200 default
Formula: (material_upcharge + bed_side1 + bed_side2) / pieces_per_sheet
"""

import json
import sys
import argparse
import datetime
import os
from pathlib import Path

MATERIAL_DB = Path(__file__).parent.parent / "pricing_data" / "material_costs.json"
QUOTES_DIR = Path(__file__).parent.parent / "quotes"

# === CONFIGURABLE DEFAULTS ===
BED_PRICE_DEFAULT = 200
SHEET_W_DEFAULT = 96.0
SHEET_H_DEFAULT = 48.0
NYC_MULTIPLIER = 1.15
BROKER_MARGINS = {"commodity": 0.35, "mid_range": 0.45, "premium": 0.55}
TIER_MATERIALS = {
    "commodity": ["foam core", "foam", "pvc", "sintra", "coroplast", "coro", "vinyl", "styrene"],
    "mid_range": ["dibond", "banner", "ultraboard", "gatorboard", "gator"],
    "premium": ["acrylic", "plexiglass", "polycarbonate", "lexan"],
}


def load_materials():
    with open(MATERIAL_DB) as f:
        return json.load(f)


def find_material(name):
    data = load_materials()
    nl = name.lower()
    for mat in data["rigid_sheets"]:
        full = f"{mat['name']} {mat['thickness'] or ''}".strip().lower()
        if nl in full or full in nl:
            return mat
    return None


def list_materials():
    data = load_materials()
    print("\nRigid Sheets (60x120 standard, some 96x48):")
    for mat in data["rigid_sheets"]:
        c = f"${mat['wholesale_cost']:.2f}" if mat['wholesale_cost'] else "--"
        print(f"  {mat['name']:20s} {mat['thickness'] or '':8s}  {c}")
    print()


def get_material_tier(name):
    nl = name.lower()
    for tier, kws in TIER_MATERIALS.items():
        if any(k in nl for k in kws):
            return tier
    return "mid_range"


def get_volume_discount(qty):
    if qty >= 200:
        return 0.35
    if qty >= 51:
        return 0.25
    if qty >= 11:
        return 0.15
    return 0.0


def calc_vendor_cost(wholesale_cost, width, height, double_sided, bed_price,
                     sheet_w=SHEET_W_DEFAULT, sheet_h=SHEET_H_DEFAULT):
    """Layer 1: What the vendor charges you."""
    # Simple layout -- estimate pieces on sheet
    across = max(1, int(sheet_w) // int(width))
    down = max(1, int(sheet_h) // int(height))
    pps = across * down
    # NOTE: actual nesting may differ; vendor example got 6 on 24x36 vs our 4
    material = round(wholesale_cost * 1.3, 2)
    bed2 = bed_price * 0.5 if double_sided else 0
    per_sheet = material + bed_price + bed2
    unit = per_sheet / pps
    return {"material_upcharge": material, "bed_side1": bed_price,
            "bed_side2": bed2, "pieces_per_sheet": pps, "total_per_sheet": round(per_sheet, 2),
            "vendor_unit": round(unit, 2)}


def calc_sell_price(vendor_unit, margin_target, vol_discount, nyc_mult):
    """Layer 2-3: What you charge the client."""
    retail = vendor_unit / (1 - margin_target)
    retail = retail * (1 - vol_discount)
    retail = retail * nyc_mult
    return round(retail, 2)


def calculate(wholesale_cost, width, height, qty, double_sided=False,
              bed_price=BED_PRICE_DEFAULT, material_name="", margin_pct=None,
              nyc_mult=NYC_MULTIPLIER, sheet_w=SHEET_W_DEFAULT, sheet_h=SHEET_H_DEFAULT):
    """Full quote calculation."""
    v = calc_vendor_cost(wholesale_cost, width, height, double_sided, bed_price, sheet_w, sheet_h)
    vendor_total = round(v["vendor_unit"] * qty, 2)

    tier = get_material_tier(material_name) if material_name else "mid_range"
    margin_target = margin_pct if margin_pct is not None else BROKER_MARGINS[tier]

    vol = get_volume_discount(qty)
    retail_unit = calc_sell_price(v["vendor_unit"], margin_target, vol, nyc_mult)
    retail_total = round(retail_unit * qty, 2)
    broker_fee = round(retail_total - vendor_total, 2)
    actual_margin = round((retail_total - vendor_total) / retail_total * 100, 1) if retail_total > 0 else 0

    sheets = (qty + v["pieces_per_sheet"] - 1) // v["pieces_per_sheet"]

    return {"wholesale_cost": wholesale_cost, **v, "sheets_needed": sheets,
            "vendor_total": vendor_total, "material_tier": tier,
            "margin_target_pct": round(margin_target * 100, 1),
            "retail_unit": retail_unit, "volume_discount_pct": round(vol * 100, 1),
            "retail_total": retail_total, "broker_fee": broker_fee,
            "actual_margin_pct": actual_margin, "nyc_mult": nyc_mult}


def print_quote(r):
    ds = "DOUBLE-SIDED" if r.get("bed_side2", 0) > 0 else "SINGLE-SIDED"
    tier = r["material_tier"].upper()
    print("=" * 55)
    print(f"  QUOTE  |  {ds}  |  TIER: {tier}")
    print("=" * 55)
    print(f"\n  LAYER 1 -- VENDOR COST")
    print(f"  {'Material cost (wholesale):':35s} ${r['wholesale_cost']:<8.2f}")
    print(f"  {'Material upcharge (+30%):':35s} ${r['material_upcharge']:<8.2f}")
    print(f"  {'Bed price (side 1):':35s} ${r['bed_side1']:<8.2f}")
    if r["bed_side2"]:
        print(f"  {'Bed price (side 2, 50%):':35s} ${r['bed_side2']:<8.2f}")
    print(f"  {'-' * 40}")
    print(f"  {'Total per sheet:':35s} ${r['total_per_sheet']:<8.2f}")
    print(f"  {'Pieces per sheet:':35s}  {r['pieces_per_sheet']:<8}")
    print(f"  {'Sheets needed:':35s}  {r['sheets_needed']:<8}")
    print(f"  {'VENDOR UNIT COST:':35s} ${r['vendor_unit']:<8.2f}")
    print(f"  {'VENDOR TOTAL:':35s} ${r['vendor_total']:<8.2f}")
    print(f"\n  LAYER 2 -- BROKER SELL PRICE")
    print(f"  {'Tier / Target margin:':35s}  {tier} / {r['margin_target_pct']}%")
    print(f"  {'Volume discount:':35s}  {r['volume_discount_pct']}%")
    print(f"  {'NYC market multiplier:':35s}  {r['nyc_mult']}x")
    print(f"  {'-' * 40}")
    print(f"  {'RETAIL UNIT PRICE:':35s} ${r['retail_unit']:<8.2f}")
    print(f"\n  {'-' * 40}")
    print(f"  {'TOTAL VENDOR COST:':35s} ${r['vendor_total']:<8.2f}")
    print(f"  {'BROKER FEE:':35s} ${r['broker_fee']:<8.2f}")
    print(f"  {'QUOTE TOTAL:':35s} ${r['retail_total']:<8.2f}")
    print(f"  {'ACTUAL MARGIN:':35s}  {r['actual_margin_pct']}%")
    print(f"\n  COMPETITIVE BENCHMARKS (24x36)")
    print(f"  {'Printleaf (NYC):':35s} $99.00")
    print(f"  {'Gorilla Printing (BK):':35s} $190-195.00")
    print(f"  {'Your price:':35s} ${r['retail_unit']:<8.2f}/unit")
    print("=" * 55)


def format_email_html(r):
    """Generate a professionally formatted HTML quote.
    
    Style: light/white background, dark/black text, #d4af37 gold accent headers.
    """
    ds = "Double-Sided" if r.get("bed_side2", 0) > 0 else "Single-Sided"
    tier = r["material_tier"].upper()
    now = datetime.datetime.now().strftime("%B %d, %Y at %I:%M %p")

    def fmt(v):
        return f"${v:,.2f}"

    bed2_row = ""
    if r["bed_side2"]:
        bed2_row = f"""
            <tr>
                <td style="padding:8px 12px;border-bottom:1px solid #e0e0e0;">Bed price (side 2, 50%)</td>
                <td style="padding:8px 12px;border-bottom:1px solid #e0e0e0;text-align:right;font-weight:bold;">{fmt(r['bed_side2'])}</td>
            </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Print Broker Quote</title>
<style>
    body {{
        margin: 0;
        padding: 0;
        background-color: #ffffff;
        font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
        color: #1a1a1a;
        line-height: 1.5;
    }}
    .container {{
        max-width: 700px;
        margin: 0 auto;
        padding: 30px 20px;
    }}
    .header {{
        background-color: #ffffff;
        border-bottom: 4px solid #d4af37;
        padding: 20px 0 16px 0;
        margin-bottom: 24px;
    }}
    .header h1 {{
        color: #d4af37;
        font-size: 28px;
        margin: 0 0 4px 0;
        font-weight: 700;
        letter-spacing: 1px;
    }}
    .header .subtitle {{
        color: #666666;
        font-size: 14px;
        margin: 0;
    }}
    .section-title {{
        color: #d4af37;
        font-size: 16px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        margin: 28px 0 10px 0;
        padding-bottom: 6px;
        border-bottom: 2px solid #d4af37;
    }}
    table {{
        width: 100%;
        border-collapse: collapse;
        margin: 8px 0 16px 0;
    }}
    th {{
        background-color: #d4af37;
        color: #ffffff;
        padding: 10px 12px;
        text-align: left;
        font-size: 13px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }}
    th:last-child {{
        text-align: right;
    }}
    td {{
        padding: 8px 12px;
        border-bottom: 1px solid #e0e0e0;
        font-size: 14px;
    }}
    td:last-child {{
        text-align: right;
        font-weight: bold;
    }}
    .total-row td {{
        font-weight: 700;
        font-size: 15px;
        border-top: 2px solid #d4af37;
        border-bottom: 2px solid #d4af37;
        padding: 10px 12px;
    }}
    .grand-total {{
        background-color: #faf8f0;
        border-left: 4px solid #d4af37;
        padding: 16px 20px;
        margin: 20px 0;
        text-align: center;
    }}
    .grand-total .label {{
        font-size: 14px;
        color: #666666;
        text-transform: uppercase;
        letter-spacing: 1px;
    }}
    .grand-total .amount {{
        font-size: 32px;
        font-weight: 700;
        color: #1a1a1a;
        margin: 4px 0;
    }}
    .grand-total .detail {{
        font-size: 13px;
        color: #888888;
    }}
    .footer {{
        margin-top: 30px;
        padding-top: 16px;
        border-top: 1px solid #e0e0e0;
        font-size: 12px;
        color: #999999;
        text-align: center;
    }}
    .badge {{
        display: inline-block;
        background-color: #d4af37;
        color: #ffffff;
        padding: 3px 10px;
        border-radius: 3px;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.5px;
    }}
</style>
</head>
<body>
<div class="container">

    <!-- HEADER -->
    <div class="header">
        <h1>PRINT BROKER QUOTE</h1>
        <p class="subtitle">Kyle's Print Broker &mdash; Jayson @ Artistic Group</p>
        <p class="subtitle" style="margin-top:2px;">Generated: {now}</p>
    </div>

    <!-- JOB SUMMARY -->
    <div class="section-title">Job Summary</div>
    <table>
        <tr><th>Property</th><th>Value</th></tr>
        <tr><td>Print type</td><td>{ds}</td></tr>
        <tr><td>Material tier</td><td>{tier}</td></tr>
        <tr><td>Quantity</td><td>{r.get('sheets_needed', 0)} sheets / {r.get('pieces_per_sheet', 0)} pcs per sheet</td></tr>
        <tr><td>Volume discount</td><td>{r['volume_discount_pct']}%</td></tr>
        <tr><td>NYC market multiplier</td><td>{r['nyc_mult']}x</td></tr>
    </table>

    <!-- LAYER 1: VENDOR COST -->
    <div class="section-title">Layer 1 &mdash; Vendor Cost (Artistic Group)</div>
    <table>
        <tr><th>Line Item</th><th>Amount</th></tr>
        <tr><td>Material cost (wholesale)</td><td>{fmt(r['wholesale_cost'])}</td></tr>
        <tr><td>Material upcharge (+30%)</td><td>{fmt(r['material_upcharge'])}</td></tr>
        <tr><td>Bed price (side 1)</td><td>{fmt(r['bed_side1'])}</td></tr>
        {bed2_row}
        <tr class="total-row"><td>Total per sheet</td><td>{fmt(r['total_per_sheet'])}</td></tr>
        <tr><td>Vendor unit cost</td><td>{fmt(r['vendor_unit'])}</td></tr>
        <tr class="total-row"><td>Vendor total ({r.get('sheets_needed', 0)} sheets)</td><td>{fmt(r['vendor_total'])}</td></tr>
    </table>

    <!-- LAYER 2: BROKER SELL PRICE -->
    <div class="section-title">Layer 2 &mdash; Broker Sell Price</div>
    <table>
        <tr><th>Line Item</th><th>Amount</th></tr>
        <tr><td>Target margin / Tier</td><td>{r['margin_target_pct']}% ({tier})</td></tr>
        <tr><td>Retail unit price</td><td>{fmt(r['retail_unit'])}</td></tr>
    </table>

    <!-- GRAND TOTAL -->
    <div class="grand-total">
        <div class="label">Quote Total</div>
        <div class="amount">{fmt(r['retail_total'])}</div>
        <div class="detail">Broker fee: {fmt(r['broker_fee'])} &nbsp;|&nbsp; Actual margin: {r['actual_margin_pct']}%</div>
    </div>

    <!-- COMPETITIVE BENCHMARKS -->
    <div class="section-title">Competitive Benchmarks</div>
    <table>
        <tr><th>Competitor</th><th>Price (24&times;36)</th></tr>
        <tr><td>Printleaf (NYC)</td><td>$99.00</td></tr>
        <tr><td>Gorilla Printing (BK)</td><td>$190&ndash;195.00</td></tr>
        <tr class="total-row"><td>Your price</td><td>{fmt(r['retail_unit'])}/unit</td></tr>
    </table>

    <!-- FOOTER -->
    <div class="footer">
        <p>Kyle's Print Broker &bull; Vendor: Jayson @ Artistic Group</p>
        <p>This quote is valid for 14 days. Pricing subject to change based on material availability.</p>
    </div>

</div>
</body>
</html>"""
    return html


def save_quote(r, email=False):
    """Save quote to /root/print-broker/quotes/quote_YYYYMMDD_HHMMSS.{txt|html}."""
    os.makedirs(QUOTES_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    if email:
        ext = ".html"
        content = format_email_html(r)
    else:
        ext = ".txt"
        # Capture text output via string buffer for consistent formatting
        import io
        buf = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = buf
        try:
            print_quote(r)
        finally:
            sys.stdout = old_stdout
        content = buf.getvalue()

    filename = f"quote_{ts}{ext}"
    filepath = QUOTES_DIR / filename
    with open(filepath, "w") as f:
        f.write(content)
    return str(filepath)


def interactive():
    print("=" * 55)
    print("  PRINT BROKER QUOTE CALCULATOR v3 -- Kyle's Print Broker")
    print("  Vendor: Jayson @ Artistic Group")
    print("=" * 55)
    list_materials()

    name = input("Material name: ").strip()
    mat = find_material(name)
    if mat and mat["wholesale_cost"]:
        cost = mat["wholesale_cost"]
        mat_name = mat["name"]
        print(f"  Found: {mat['name']} {mat['thickness'] or ''} @ ${cost:.2f}")
    else:
        cost = float(input("Wholesale material cost ($): ") or "0")
        mat_name = name

    width = float(input("Width (inches): "))
    height = float(input("Height (inches): "))
    qty = int(input("Quantity: ") or "1")
    ds = input("Double-sided? (y/N): ").lower().startswith("y")
    bp = float(input(f"Bed price [${BED_PRICE_DEFAULT}]: ") or str(BED_PRICE_DEFAULT))

    detected = get_material_tier(mat_name)
    print(f"\n  Detected tier: {detected.upper()} ({BROKER_MARGINS[detected] * 100:.0f}% margin)")
    print(f"  Options: 1) Commodity 35%  2) Mid-Range 45%  3) Premium 55%  4) Custom")
    ti = input("  Override? [Enter to accept]: ").strip()
    if ti == "1":
        mp = 0.35
    elif ti == "2":
        mp = 0.45
    elif ti == "3":
        mp = 0.55
    elif ti == "4":
        mp = float(input("  Custom margin %: ")) / 100
    else:
        mp = None

    r = calculate(cost, width, height, qty, ds, bp, mat_name, mp)
    print()
    print_quote(r)

    # Prompt for save/email in interactive mode
    save_choice = input("\nSave quote to file? (t=text, h=html, Enter=skip): ").strip().lower()
    if save_choice in ("t", "text"):
        path = save_quote(r, email=False)
        print(f"  Quote saved: {path}")
    elif save_choice in ("h", "html"):
        path = save_quote(r, email=True)
        print(f"  Quote saved: {path}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        p = argparse.ArgumentParser(
            description="Print broker quote calculator v3 — Kyle's Print Broker (Jayson @ Artistic Group)"
        )
        p.add_argument("--material", help="Material name (looked up in DB)")
        p.add_argument("--cost", type=float, help="Wholesale material cost ($)")
        p.add_argument("--width", type=float, required=True, help="Width in inches")
        p.add_argument("--height", type=float, required=True, help="Height in inches")
        p.add_argument("--qty", type=int, required=True, help="Quantity of pieces")
        p.add_argument("--double-sided", action="store_true", help="Double-sided print")
        p.add_argument("--bed-price", type=float, default=BED_PRICE_DEFAULT, help=f"Bed price per sheet (default: ${BED_PRICE_DEFAULT})")
        p.add_argument("--sheet-w", type=float, default=SHEET_W_DEFAULT, help=f"Sheet width inches (default: {SHEET_W_DEFAULT:.0f})")
        p.add_argument("--sheet-h", type=float, default=SHEET_H_DEFAULT, help=f"Sheet height inches (default: {SHEET_H_DEFAULT:.0f})")
        p.add_argument("--margin", type=float, help="Broker margin percent (auto-detected from tier if omitted)")
        p.add_argument("--nyc", type=float, default=NYC_MULTIPLIER, help="NYC market multiplier (default: 1.15)")
        p.add_argument("--email", action="store_true", help="Generate HTML email-ready quote and print filename to stdout")
        p.add_argument("--save", action="store_true", help="Save quote to /root/print-broker/quotes/ directory")
        a = p.parse_args()

        cost = a.cost
        mat_name = a.material or ""
        if a.material and not cost:
            m = find_material(a.material)
            if m and m["wholesale_cost"]:
                cost = m["wholesale_cost"]
                mat_name = m["name"]
                print(f"Found: {m['name']} {m['thickness'] or ''} @ ${cost:.2f}")
        if not cost:
            print("Error: need --cost or --material matching DB")
            sys.exit(1)

        mp = a.margin / 100 if a.margin is not None else None
        r = calculate(cost, a.width, a.height, a.qty, a.double_sided,
                      a.bed_price, mat_name, mp, a.nyc, a.sheet_w, a.sheet_h)

        if a.email:
            html_path = save_quote(r, email=True)
            print(html_path)
        else:
            print_quote(r)
            if a.save:
                txt_path = save_quote(r, email=False)
                print(f"\nQuote saved: {txt_path}")
    else:
        interactive()
