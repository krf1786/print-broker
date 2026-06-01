#!/usr/bin/env python3
"""
Print Broker Quote Calculator v4 — Vendor-Independent Pricing Engine.

Architecture: BHR Costing + MaxRects Nesting + Vendor Plugins +
              Surcharge Stack + Tiered Margin + Competitive Benchmarks.

Usage:
  # Jayson vendor
  python3 quote_calculator.py --vendor jayson --material "Foam Core" --width 24 --height 36 --qty 50

  # Market benchmarks (vendor-independent)
  python3 quote_calculator.py --vendor market --material "Foam Core" --width 24 --height 36 --qty 50

  # Full options
  python3 quote_calculator.py --vendor jayson --material "Acrylic" --width 12 --height 18 --qty 25 \\
      --double-sided --contour-cut --contour-inches 48 --vdp 50 --rush next_day --email --save

Interactive mode (no args): walk through quote creation.
"""
import argparse, json, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
QUOTES_DIR = ROOT / "quotes"
QUOTES_DIR.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT))

from engine.types import (
    FinishType, RushTier, VendorMode, MaterialTier, BHRProfile,
    QuoteResult, VendorCost, SurchargeResult, MaterialSpec,
)
from engine.costing import compute_vendor_cost
from engine.nesting import maxrects_bssf
from engine.surcharges import compute_surcharges, load_config as load_surcharge_config
from engine.margin import apply_margin, competitive_check, _load_config as load_margin_config
from engine.vendors import load_plugins, resolve_material
from engine.output import format_terminal, format_email_html, format_json
from engine.benchmarks import load_benchmarks


# Default BHR profile for Fujifilm Acuity Prime flatbed UV (96x48)
# Research: BHR $85-102/hr for flatbed UV in NYC metro. 5min print + 2min setup.
ACUITY_PRIME_BHR = BHRProfile(
    machine_name="Fujifilm Acuity Prime",
    bhr=100.0,                        # $100/hr fully burdened
    print_time_per_sheet_min=5.0,     # ~5 min for full 4x8 sheet
    setup_time_per_sheet_min=2.0,     # 2 min setup per sheet
)


def generate_quote(
    width: float,
    height: float,
    quantity: int,
    material_name: str = "",
    double_sided: bool = False,
    finish_types: list[FinishType] | None = None,
    rush_tier: RushTier = RushTier.STANDARD,
    vdp_records: int = 0,
    contour_cut_linear_inches: float = 0.0,
    vendor_mode: VendorMode = VendorMode.AUTO,
    margin_pct: float | None = None,
    bed_price_override: float | None = None,
    vendor_pps: int | None = None,
    nyc: float = 1.0,
    bhr_profile: BHRProfile | None = None,
) -> QuoteResult:
    """Generate a complete print broker quote using the pricing engine."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    quote_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    bhr = bhr_profile or ACUITY_PRIME_BHR
    finish_types = finish_types or []

    # 1. Load vendor plugins and resolve material
    plugins = load_plugins(bed_price_override=bed_price_override)

    if vendor_mode == VendorMode.AUTO:
        mat = resolve_material(material_name, None, VendorMode.JAYSON, plugins)
        if mat is None:
            mat = resolve_material(material_name, None, VendorMode.MARKET, plugins)
    else:
        mat = resolve_material(material_name, None, vendor_mode, plugins)

    if mat is None:
        raise ValueError(
            f"Material '{material_name}' not found for vendor '{vendor_mode.value}'. "
            f"Try --vendor market for industry defaults."
        )

    # 2. Get vendor-specific parameters
    plugin = plugins[mat.source == "jayson_db" and VendorMode.JAYSON or VendorMode.MARKET]
    upcharge_pct = plugin.get_material_upcharge_pct()
    bed_override = plugin.get_bed_price(mat, width, height, quantity)

    # Honor CLI bed price even if plugin doesn't provide one
    if bed_price_override is not None:
        bed_override = bed_price_override

    # 3. Compute vendor cost via BHR engine (or bed_price override)
    vendor_cost = compute_vendor_cost(
        material=mat,
        width=width, height=height, quantity=quantity,
        double_sided=double_sided,
        bhr_profile=bhr,
        nesting_fn=maxrects_bssf,
        material_upcharge_pct=upcharge_pct,
        bed_price_override=bed_override if bed_override else None,
        pieces_per_sheet_override=vendor_pps,
    )

    # 4. Compute surcharges (merge NYC override into defaults)
    import copy
    surcharge_config = copy.deepcopy(load_surcharge_config())
    surcharge_config["surcharges"]["nyc_multiplier"] = nyc
    surcharges = compute_surcharges(
        finish_types=finish_types,
        rush_tier=rush_tier,
        vdp_records=vdp_records,
        contour_cut_linear_inches=contour_cut_linear_inches,
        quantity=quantity,
        config=surcharge_config,
    )

    # 5. Apply margin
    tier_margin = margin_pct if margin_pct is not None else None
    retail_unit, retail_total, broker_fee, actual_margin = apply_margin(
        vendor_unit_cost=vendor_cost.vendor_unit_cost,
        quantity=quantity,
        material_tier=mat.tier,
        surcharges=surcharges,
        override_margin_pct=tier_margin,
    )

    # 6. Competitive benchmarks
    benchmarks = load_benchmarks()
    warnings, comparison = competitive_check(
        retail_unit=retail_unit,
        material_name=mat.name,
        width=width,
        height=height,
        benchmarks=benchmarks,
    )

    return QuoteResult(
        material=mat,
        width=width, height=height, quantity=quantity,
        double_sided=double_sided,
        finish_types=finish_types,
        rush_tier=rush_tier, vdp_records=vdp_records,
        vendor_mode=vendor_mode,
        margin_pct=margin_pct or 0.0,
        vendor_cost=vendor_cost,
        surcharges=surcharges,
        retail_unit=retail_unit, retail_total=retail_total,
        broker_fee=broker_fee, actual_margin_pct=actual_margin,
        competitive_benchmarks=comparison,
        warnings=warnings,
        generated_at=now, quote_id=quote_id,
    )


# ── CLI ────────────────────────────────────────────────────────────

def build_parser():
    p = argparse.ArgumentParser(
        description="Print Broker v4 — Vendor-Independent Pricing Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --vendor jayson --material "Foam Core" --width 24 --height 36 --qty 50
  %(prog)s --vendor market --material "Foam Core" --width 24 --height 36 --qty 50 --email
  %(prog)s --vendor jayson --material "Acrylic" --width 12 --height 18 --qty 25 --contour-cut --vdp 50
        """,
    )
    p.add_argument("--width", type=float, required=True, help="Width (inches)")
    p.add_argument("--height", type=float, required=True, help="Height (inches)")
    p.add_argument("--qty", type=int, required=True, help="Quantity")
    p.add_argument("--material", required=True, help="Material name")
    p.add_argument("--vendor", default="auto", choices=["jayson", "market", "auto"], help="Vendor mode")
    p.add_argument("--bed-price", type=float, help="Override bed price per sheet")
    p.add_argument("--vendor-pps", type=int, help="Override pieces per sheet (e.g., 6 for 24x36 from Jayson)")
    p.add_argument("--double-sided", action="store_true", help="Double-sided")
    p.add_argument("--contour-cut", action="store_true", help="Include contour cutting")
    p.add_argument("--contour-inches", type=float, default=0.0, help="Linear inches for contour cut")
    p.add_argument("--vdp", type=int, default=0, help="Variable data records")
    p.add_argument("--rush", default="standard", choices=["standard","three_day","two_day","next_day","same_day"])
    p.add_argument("--margin", type=float, help="Broker margin %% (auto if omitted)")
    p.add_argument("--email", action="store_true", help="HTML email-ready output")
    p.add_argument("--json", action="store_true", help="JSON output")
    p.add_argument("--save", action="store_true", help="Save to quotes/")
    p.add_argument("--compare", action="store_true", help="Compare Jayson vs Market side by side")
    p.add_argument("--bhr", type=float, default=100.0, help="BHR rate $/hr (default: 100)")
    return p


def cli():
    args = build_parser().parse_args()
    vendor_mode = VendorMode(args.vendor)
    finish_types = [FinishType.CONTOUR_CUT] if args.contour_cut else []
    rush_tier = RushTier(args.rush)
    margin_pct = args.margin / 100 if args.margin is not None else None

    bhr = BHRProfile(
        machine_name="Fujifilm Acuity Prime",
        bhr=args.bhr,
        print_time_per_sheet_min=5.0,
        setup_time_per_sheet_min=2.0,
    )

    try:
        if args.compare:
            # Run both modes
            quote_jayson = generate_quote(
                width=args.width, height=args.height, quantity=args.qty,
                material_name=args.material,
                double_sided=args.double_sided,
                finish_types=finish_types,
                rush_tier=rush_tier,
                vdp_records=args.vdp,
                contour_cut_linear_inches=args.contour_inches,
                vendor_mode=VendorMode.JAYSON,
                margin_pct=margin_pct,
                bed_price_override=args.bed_price,
                vendor_pps=args.vendor_pps,
                bhr_profile=bhr,
            )
            quote_market = generate_quote(
                width=args.width, height=args.height, quantity=args.qty,
                material_name=args.material,
                double_sided=args.double_sided,
                finish_types=finish_types,
                rush_tier=rush_tier,
                vdp_records=args.vdp,
                contour_cut_linear_inches=args.contour_inches,
                vendor_mode=VendorMode.MARKET,
                margin_pct=margin_pct,
                vendor_pps=args.vendor_pps,
                bhr_profile=bhr,
            )
            from engine.output import format_benchmark_comparison
            print(format_benchmark_comparison([quote_jayson, quote_market]))
        else:
            quote = generate_quote(
                width=args.width, height=args.height, quantity=args.qty,
                material_name=args.material,
                double_sided=args.double_sided,
                finish_types=finish_types,
                rush_tier=rush_tier,
                vdp_records=args.vdp,
                contour_cut_linear_inches=args.contour_inches,
                vendor_mode=vendor_mode,
                margin_pct=margin_pct,
                bed_price_override=args.bed_price,
                vendor_pps=args.vendor_pps,
                bhr_profile=bhr,
            )
            if args.json:
                print(format_json(quote))
            else:
                print(format_terminal(quote))
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if args.save or args.email:
        if args.compare:
            ts = quote_jayson.quote_id
            if args.email:
                p = QUOTES_DIR / f"quote_{ts}_jayson.html"
                p.write_text(format_email_html(quote_jayson))
                p2 = QUOTES_DIR / f"quote_{ts}_market.html"
                p2.write_text(format_email_html(quote_market))
                print(f"\nHTML saved: {p}\n            {p2}")
            else:
                from engine.output import format_benchmark_comparison
                p = QUOTES_DIR / f"quote_{ts}_compare.txt"
                p.write_text(format_benchmark_comparison([quote_jayson, quote_market]))
                print(f"\nSaved: {p}")
        else:
            ts = quote.quote_id
            if args.email:
                p = QUOTES_DIR / f"quote_{ts}.html"
                p.write_text(format_email_html(quote))
                print(f"\nHTML saved: {p}")
            else:
                p = QUOTES_DIR / f"quote_{ts}.txt"
                p.write_text(format_terminal(quote))
                print(f"\nSaved: {p}")


def interactive():
    """Walk through quote creation interactively."""
    print("=" * 60)
    print("  PRINT BROKER QUOTE v4 — Vendor-Independent")
    print("  Kyle's Print Broker")
    print("=" * 60)
    print("\n  Vendor: 1) Jayson  2) Market  3) Auto [3]")
    vm = input("  > ").strip()
    vmap = {"1": "jayson", "2": "market", "": "auto", "3": "auto"}
    vendor_mode = VendorMode(vmap.get(vm, "auto"))

    mat_name = input("\n  Material: ").strip()
    w = float(input("  Width (in): "))
    h = float(input("  Height (in): "))
    qty = int(input("  Qty: ") or "1")
    ds = input("  Double-sided? (y/N): ").lower().startswith("y")
    cc = input("  Contour cut? (y/N): ").lower().startswith("y")
    ci = float(input("    Linear inches: ") or "0") if cc else 0.0
    vdp = int(input("  VDP records (0=none): ") or "0")
    rmap = {"": "standard", "1": "standard", "2": "three_day", "3": "two_day", "4": "next_day", "5": "same_day"}
    print("  Rush: 1)Std 2)3-Day 3)2-Day 4)Next 5)Same [1]")
    rush_tier = RushTier(rmap.get(input("  > ").strip(), "standard"))
    mstr = input("  Margin % [auto]: ").strip()
    margin_pct = float(mstr) / 100 if mstr else None

    finish_types = [FinishType.CONTOUR_CUT] if cc else []

    try:
        quote = generate_quote(
            width=w, height=h, quantity=qty, material_name=mat_name,
            double_sided=ds, finish_types=finish_types,
            rush_tier=rush_tier, vdp_records=vdp,
            contour_cut_linear_inches=ci,
            vendor_mode=vendor_mode,
            margin_pct=margin_pct,
        )
    except ValueError as e:
        print(f"\n  Error: {e}")
        return

    print("\n" + format_terminal(quote))

    sv = input("\n  Save? (t=text h=html n=no) [n]: ").strip().lower()
    if sv in ("t", "txt"):
        p = QUOTES_DIR / f"quote_{quote.quote_id}.txt"
        p.write_text(format_terminal(quote))
        print(f"  Saved: {p}")
    elif sv in ("h", "html"):
        p = QUOTES_DIR / f"quote_{quote.quote_id}.html"
        p.write_text(format_email_html(quote))
        print(f"  Saved: {p}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cli()
    else:
        interactive()
