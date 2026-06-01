"""
Output formatters for the Print Broker Pricing Engine.

Produces terminal display, email-ready HTML (light bg, gold accents),
JSON structured output, and competitive benchmark comparisons.
"""

import json
from datetime import datetime

from engine.types import (
    QuoteResult, SurchargeResult, VendorCost, SheetCost, MaterialSpec,
    FinishType, RushTier, VendorMode,
)


# ── Terminal ───────────────────────────────────────────────────────

def format_terminal(quote: QuoteResult) -> str:
    """Format quote for terminal display."""
    v = quote.vendor_cost
    s = quote.surcharges
    sc = v.sheet_cost
    m = quote.material

    lines = []
    lines.append("=" * 60)
    lines.append(f"  PRINT BROKER QUOTE  |  Vendor: {m.vendor_name}")
    lines.append(f"  Generated: {quote.generated_at[:19]}")
    lines.append("=" * 60)

    # Job summary
    ds = "DOUBLE-SIDED" if quote.double_sided else "SINGLE-SIDED"
    finishes = ", ".join(f.value for f in quote.finish_types) if quote.finish_types else "none"
    rush = quote.rush_tier.value
    lines.append(f"\n  {'Job:':20s} {quote.quantity}x {quote.width:.0f}\u00d7{quote.height:.0f}\" {m.name} ({m.thickness or 'n/a'})")
    lines.append(f"  {'Print type:':20s} {ds}")
    lines.append(f"  {'Material tier:':20s} {m.tier.value.upper()}")
    lines.append(f"  {'Finishes:':20s} {finishes}")
    lines.append(f"  {'Rush:':20s} {rush}")
    lines.append(f"  {'Vendor mode:':20s} {quote.vendor_mode.value}")

    # Layer 1: Vendor cost
    lines.append(f"\n  {'─' * 50}")
    lines.append(f"  LAYER 1 — VENDOR COST")
    lines.append(f"  {'─' * 50}")
    lines.append(f"  {'Material (wholesale):':35s} ${sc.material_cost:>8.2f}")
    upcharge_label = f"Material upcharge (+{sc.material_upcharge_pct*100:.0f}%):"
    lines.append(f"  {upcharge_label:35s} ${sc.material_upcharge_amount:>8.2f}")
    lines.append(f"  {'Machine cost (BHR):':35s} ${sc.machine_cost:>8.2f}")
    if quote.double_sided:
        lines.append(f"  {'Second pass (50%):':35s} ${sc.machine_cost * 0.5:>8.2f}")
    lines.append(f"  {' ' * 35}  {'──────':>8}")
    lines.append(f"  {'Total per sheet:':35s} ${sc.total_per_sheet:>8.2f}")
    lines.append(f"  {'Pieces per sheet:':35s}  {v.pieces_per_sheet:>8}")
    lines.append(f"  {'Sheet utilization:':35s}  {v.utilization*100:>7.1f}%")
    lines.append(f"  {'Sheets needed:':35s}  {v.sheets_needed:>8}")
    lines.append(f"  {'VENDOR UNIT COST:':35s} ${v.vendor_unit_cost:>8.2f}")
    lines.append(f"  {'VENDOR TOTAL:':35s} ${v.vendor_total:>8.2f}")

    # Layer 2: Surcharges
    if any([s.contour_cut_cost, s.vdp_setup_cost, s.rush_multiplier > 0, s.minimum_fee_applied]):
        lines.append(f"\n  {'─' * 50}")
        lines.append(f"  SURCHARGES")
        lines.append(f"  {'─' * 50}")
        if s.contour_cut_cost:
            ci_label = f"Contour cut ({s.contour_cut_linear_inches:.0f}in):"
            lines.append(f"  {ci_label:35s} ${s.contour_cut_cost:>8.2f}")
        if s.vdp_setup_cost:
            lines.append(f"  {'VDP setup ({quote.vdp_records} recs):':35s} ${s.vdp_setup_cost:>8.2f}")
        if s.rush_multiplier:
            lines.append(f"  {'Rush premium:':35s}  {s.rush_multiplier*100:>7.1f}%")
        if s.volume_discount_pct:
            lines.append(f"  {'Volume discount:':35s} -{s.volume_discount_pct*100:>7.1f}%")
        if s.nyc_multiplier != 1.0:
            lines.append(f"  {'NYC metro multiplier:':35s}  {s.nyc_multiplier:>.2f}x")
        if s.minimum_fee_applied:
            lines.append(f"  {'(Minimum job fee applied)':35s}")

    # Layer 3: Retail
    lines.append(f"\n  {'─' * 50}")
    lines.append(f"  LAYER 3 — BROKER SELL PRICE")
    lines.append(f"  {'─' * 50}")
    lines.append(f"  {'RETAIL UNIT PRICE:':35s} ${quote.retail_unit:>8.2f}")
    lines.append(f"  {'RETAIL TOTAL:':35s} ${quote.retail_total:>8.2f}")
    lines.append(f"  {'Broker fee:':35s} ${quote.broker_fee:>8.2f}")
    lines.append(f"  {'Actual margin:':35s}  {quote.actual_margin_pct:.1f}%")

    # Benchmarks
    if quote.competitive_benchmarks:
        lines.append(f"\n  {'─' * 50}")
        lines.append(f"  COMPETITIVE BENCHMARKS ({quote.width:.0f}\u00d7{quote.height:.0f}\")")
        lines.append(f"  {'─' * 50}")
        for name, price in quote.competitive_benchmarks.items():
            lines.append(f"  {name + ':':35s} ${price:>8.2f}")

    # Warnings
    if quote.warnings:
        lines.append(f"\n  \u26a0  WARNINGS:")
        for w in quote.warnings:
            lines.append(f"     \u2022 {w}")

    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


# ── HTML Email ─────────────────────────────────────────────────────

def format_email_html(quote: QuoteResult) -> str:
    """Format quote as email-ready HTML with light bg, gold accents."""
    v = quote.vendor_cost
    s = quote.surcharges
    sc = v.sheet_cost
    m = quote.material

    ds = "Double-Sided" if quote.double_sided else "Single-Sided"
    finishes = ", ".join(f.value.replace("_", " ").title() for f in quote.finish_types) or "None"
    rush = quote.rush_tier.value.replace("_", " ").title()

    def row(label, value, bold=False):
        b = 'font-weight:700;' if bold else ''
        return f'<tr><td style="{b}padding:8px 12px;border-bottom:1px solid #e0e0e0;">{label}</td><td style="{b}padding:8px 12px;border-bottom:1px solid #e0e0e0;text-align:right;">{value}</td></tr>'

    surcharge_rows = ""
    if s.contour_cut_cost:
        surcharge_rows += row("Contour cut", f'${s.contour_cut_cost:,.2f}')
    if s.vdp_setup_cost:
        surcharge_rows += row(f"VDP setup ({quote.vdp_records} records)", f'${s.vdp_setup_cost:,.2f}')
    if s.rush_multiplier:
        surcharge_rows += row("Rush premium", f'{s.rush_multiplier*100:.0f}%')
    if s.volume_discount_pct:
        surcharge_rows += row("Volume discount", f'-{s.volume_discount_pct*100:.0f}%')
    if s.nyc_multiplier != 1.0:
        surcharge_rows += row("NYC metro multiplier", f'{s.nyc_multiplier:.2f}x')

    benchmark_rows = ""
    for name, price in quote.competitive_benchmarks.items():
        b = 'font-weight:700;' if name == "Your price" else ''
        benchmark_rows += f'<tr><td style="{b}padding:8px 12px;border-bottom:1px solid #e0e0e0;">{name}</td><td style="{b}padding:8px 12px;border-bottom:1px solid #e0e0e0;text-align:right;">${price:,.2f}</td></tr>'

    warning_html = ""
    if quote.warnings:
        wlist = "".join(f"<li>{w}</li>" for w in quote.warnings)
        warning_html = f'<div style="background:#fff3cd;border-left:4px solid #ffc107;padding:12px 16px;margin:16px 0;font-size:13px;"><strong>\u26a0 Warnings</strong><ul style="margin:4px 0 0 16px;">{wlist}</ul></div>'

    # Precompute conditional HTML blocks to avoid nested f-string issues in Python 3.11
    _surge_html = ""
    if surcharge_rows:
        _surge_html = f'<div style="color:#d4af37;font-size:16px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;margin:28px 0 10px 0;padding-bottom:6px;border-bottom:2px solid #d4af37;">Surcharges</div>\n    <table style="width:100%;border-collapse:collapse;margin:8px 0 16px 0;">\n        {surcharge_rows}\n    </table>'

    _bench_html = ""
    if quote.competitive_benchmarks:
        _bench_html = f'<div style="color:#d4af37;font-size:16px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;margin:28px 0 10px 0;padding-bottom:6px;border-bottom:2px solid #d4af37;">Competitive Benchmarks ({quote.width:.0f}\u00d7{quote.height:.0f}")</div>\n    <table style="width:100%;border-collapse:collapse;margin:8px 0 16px 0;">\n        {benchmark_rows}\n    </table>'

    _prod_name = f'{quote.quantity}x {quote.width:.0f}\u00d7{quote.height:.0f}" {m.name} ({m.thickness or "n/a"})'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Print Broker Quote</title>
</head>
<body style="margin:0;padding:0;background-color:#ffffff;font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif;color:#1a1a1a;line-height:1.5;">
<div style="max-width:700px;margin:0 auto;padding:30px 20px;">

    <div style="border-bottom:4px solid #d4af37;padding:20px 0 16px 0;margin-bottom:24px;">
        <h1 style="color:#d4af37;font-size:28px;margin:0 0 4px 0;font-weight:700;letter-spacing:1px;">PRINT BROKER QUOTE</h1>
        <p style="color:#666;font-size:14px;margin:0;">Kyle's Print Broker — {m.vendor_name}</p>
        <p style="color:#999;font-size:12px;margin:2px 0 0 0;">{quote.generated_at[:19]}</p>
    </div>

    <div style="color:#d4af37;font-size:16px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;margin:28px 0 10px 0;padding-bottom:6px;border-bottom:2px solid #d4af37;">Job Summary</div>
    <table style="width:100%;border-collapse:collapse;margin:8px 0 16px 0;">
        {row("Product", _prod_name)}
        {row("Print type", ds)}
        {row("Material tier", m.tier.value.upper())}
        {row("Finishes", finishes)}
        {row("Rush", rush)}
        {row("Vendor mode", quote.vendor_mode.value)}
        {row("Quantity", str(quote.quantity))}
    </table>

    <div style="color:#d4af37;font-size:16px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;margin:28px 0 10px 0;padding-bottom:6px;border-bottom:2px solid #d4af37;">Layer 1 — Vendor Cost ({m.vendor_name})</div>
    <table style="width:100%;border-collapse:collapse;margin:8px 0 16px 0;">
        {row("Material (wholesale)", f'${sc.material_cost:,.2f}')}
        {row(f"Material upcharge (+{sc.material_upcharge_pct*100:.0f}%)", f'${sc.material_upcharge_amount:,.2f}')}
        {row("Machine cost (BHR)", f'${sc.machine_cost:,.2f}')}
        {row(f"Pieces per sheet ({v.utilization*100:.0f}% util.)", str(v.pieces_per_sheet))}
        {row("Total per sheet", f'${sc.total_per_sheet:,.2f}', True)}
        {row("Sheets needed", str(v.sheets_needed))}
        {row("Vendor unit cost", f'${v.vendor_unit_cost:,.2f}', True)}
        {row("Vendor total", f'${v.vendor_total:,.2f}', True)}
    </table>

    {_surge_html}

    <div style="color:#d4af37;font-size:16px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;margin:28px 0 10px 0;padding-bottom:6px;border-bottom:2px solid #d4af37;">Layer 2 — Broker Sell Price</div>
    <table style="width:100%;border-collapse:collapse;margin:8px 0 16px 0;">
        {row("Target margin", f'{quote.margin_pct*100:.0f}% ({m.tier.value})')}
        {row("Retail unit price", f'${quote.retail_unit:,.2f}', True)}
    </table>

    <div style="background-color:#faf8f0;border-left:4px solid #d4af37;padding:16px 20px;margin:20px 0;text-align:center;">
        <div style="font-size:14px;color:#666;text-transform:uppercase;letter-spacing:1px;">Quote Total</div>
        <div style="font-size:32px;font-weight:700;color:#1a1a1a;margin:4px 0;">${quote.retail_total:,.2f}</div>
        <div style="font-size:13px;color:#888;">Broker fee: ${quote.broker_fee:,.2f} &nbsp;|&nbsp; Actual margin: {quote.actual_margin_pct:.1f}%</div>
    </div>

    {_bench_html}

    {warning_html}

    <div style="margin-top:30px;padding-top:16px;border-top:1px solid #e0e0e0;font-size:12px;color:#999;text-align:center;">
        <p>Kyle's Print Broker • Vendor: {m.vendor_name}</p>
        <p>This quote is valid for 14 days. Pricing subject to change based on material availability.</p>
    </div>

</div>
</body>
</html>"""


# ── JSON ───────────────────────────────────────────────────────────

def format_json(quote: QuoteResult) -> str:
    """Format quote as structured JSON."""
    s = quote.surcharges
    v = quote.vendor_cost
    sc = v.sheet_cost
    m = quote.material

    return json.dumps({
        "quote_id": quote.quote_id,
        "generated_at": quote.generated_at,
        "vendor": quote.vendor_mode.value,
        "vendor_name": m.vendor_name,
        "material": {
            "name": m.name,
            "thickness": m.thickness,
            "wholesale_cost": sc.material_cost,
            "upcharge_pct": sc.material_upcharge_pct,
            "upcharge_amount": sc.material_upcharge_amount,
            "tier": m.tier.value,
            "source": m.source,
        },
        "job": {
            "width": quote.width,
            "height": quote.height,
            "quantity": quote.quantity,
            "double_sided": quote.double_sided,
            "finishes": [f.value for f in quote.finish_types],
            "rush": quote.rush_tier.value,
            "vdp_records": quote.vdp_records,
        },
        "vendor_cost": {
            "machine_cost": sc.machine_cost,
            "total_per_sheet": sc.total_per_sheet,
            "pieces_per_sheet": v.pieces_per_sheet,
            "sheets_needed": v.sheets_needed,
            "utilization": v.utilization,
            "unit_cost": v.vendor_unit_cost,
            "total": v.vendor_total,
        },
        "surcharges": {
            "contour_cut": s.contour_cut_cost,
            "vdp_setup": s.vdp_setup_cost,
            "rush_tier": s.rush_tier.value,
            "rush_multiplier": s.rush_multiplier,
            "volume_discount_pct": s.volume_discount_pct,
            "nyc_multiplier": s.nyc_multiplier,
            "minimum_fee_applied": s.minimum_fee_applied,
            "total_per_unit": s.total_surcharge_per_unit,
        },
        "retail": {
            "unit_price": quote.retail_unit,
            "total": quote.retail_total,
            "broker_fee": quote.broker_fee,
            "actual_margin_pct": quote.actual_margin_pct,
            "target_margin_pct": quote.margin_pct * 100,
        },
        "benchmarks": quote.competitive_benchmarks,
        "warnings": quote.warnings,
    }, indent=2)


# ── Benchmark Comparison ───────────────────────────────────────────

def format_benchmark_comparison(quotes: list[QuoteResult]) -> str:
    """Format a side-by-side comparison of multiple vendor quotes."""
    lines = ["=" * 70]
    lines.append("  VENDOR COMPARISON")
    lines.append("=" * 70)
    lines.append(f"\n  {'Vendor':<20s} {'Unit':>10s} {'Total':>12s} {'Margin':>8s} {'PPS':>5s}")
    lines.append(f"  {'─' * 60}")

    for q in quotes:
        v = q.vendor_cost
        name = q.material.vendor_name[:20]
        lines.append(
            f"  {name:<20s} ${q.retail_unit:>9.2f} ${q.retail_total:>11.2f} "
            f"{q.actual_margin_pct:>7.1f}% {v.pieces_per_sheet:>4d}"
        )

    lines.append("=" * 70)
    return "\n".join(lines)
