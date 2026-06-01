"""
Unified Vendor Comparison Engine

Runs a single job spec through ALL registered vendor plugins
and returns side-by-side pricing. Each vendor uses its own
pricing model — Jayson (material+bed), Zak (substrate×2+labor),
Square Signs (base+rate×sqft), Market (industry benchmarks).

Usage:
    from engine.compare import compare_all
    result = compare_all(material_name="Foam Core", width=24, height=36, quantity=5)
    # result.vendors = {JaysonQuote, ZakQuote, SquareSignsQuote, ...}
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from engine.types import VendorMode
from engine.vendors import load_plugins, resolve_material


@dataclass
class VendorQuote:
    """Single vendor's quote result."""
    vendor_name: str
    vendor_mode: str           # "jayson", "zak", "square_signs", "market"
    unit_price: float          # $ per piece
    total_price: float         # unit_price × qty
    pricing_model: str         # brief explanation of how price was derived
    formula: str               # the actual formula shown
    breakdown: dict = field(default_factory=dict)  # vendor-specific detail
    error: Optional[str] = None
    available: bool = True     # False if material not found for this vendor
    notes: str = ""


@dataclass
class ComparisonResult:
    """Side-by-side comparison from all vendors."""
    job: dict
    vendors: list[VendorQuote]
    best_price: Optional[VendorQuote] = None
    average_price: float = 0.0
    price_range: str = ""
    generated_at: str = ""
    comparison_id: str = ""


def compare_all(
    material_name: str,
    width: float,
    height: float,
    quantity: int = 1,
    thickness: str = "",
    double_sided: bool = False,
) -> ComparisonResult:
    """
    Run a job through every available vendor and return side-by-side quotes.

    Args:
        material_name: e.g. "Foam Core", "Vinyl Banner", "Dibond"
        width, height: dimensions in inches
        quantity: number of pieces
        thickness: optional, e.g. "3/16\""
        double_sided: True for double-sided printing

    Returns:
        ComparisonResult with all vendor quotes and analysis
    """
    now = datetime.now(timezone.utc)
    comparison_id = now.strftime("%Y%m%d_%H%M%S_cmp")
    generated_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    plugins = load_plugins()
    area_sqft = (width * height) / 144.0

    vendors: list[VendorQuote] = []

    # ── 1. Jayson @ Artistic Group ──────────────────────────────────
    try:
        jayson = plugins[VendorMode.JAYSON]
        mat = jayson.resolve_material(material_name, thickness or None)
        if mat:
            from engine.types import BHRProfile
            from engine.costing import compute_vendor_cost
            from engine.nesting import maxrects_bssf

            bhr = BHRProfile(
                machine_name="Fujifilm Acuity Prime",
                bhr=100.0,
                print_time_per_sheet_min=5.0,
                setup_time_per_sheet_min=2.0,
            )
            upcharge = jayson.get_material_upcharge_pct()
            bed = jayson.get_bed_price(mat, width, height, quantity)
            vc = compute_vendor_cost(
                material=mat, width=width, height=height, quantity=quantity,
                double_sided=double_sided, bhr_profile=bhr,
                nesting_fn=maxrects_bssf, material_upcharge_pct=upcharge,
                bed_price_override=bed,
            )
            unit = round(vc.vendor_unit_cost, 2)
            vendors.append(VendorQuote(
                vendor_name="Jayson @ Artistic Group",
                vendor_mode="jayson",
                unit_price=unit,
                total_price=round(unit * quantity, 2),
                pricing_model="Material+30% + Bed Price ($200) per sheet, divided by pieces",
                formula=f"( ${mat.wholesale_cost_per_sheet:.2f} × 1.30 + $200.00 ) / {vc.pieces_per_sheet} = ${unit:.2f}",
                breakdown={
                    "material_cost": mat.wholesale_cost_per_sheet,
                    "material_upcharge": "30%",
                    "bed_price": bed,
                    "sheet_size": f"{mat.sheet_size[0]:.0f}×{mat.sheet_size[1]:.0f}\"",
                    "pieces_per_sheet": vc.pieces_per_sheet,
                    "sheets_needed": vc.sheets_needed,
                    "utilization": round(vc.utilization * 100, 1),
                },
            ))
        else:
            vendors.append(VendorQuote(
                vendor_name="Jayson @ Artistic Group",
                vendor_mode="jayson",
                unit_price=0, total_price=0,
                pricing_model="N/A", formula="N/A",
                available=False,
                notes=f"Material '{material_name}' not in Jayson's database",
            ))
    except Exception as e:
        vendors.append(VendorQuote(
            vendor_name="Jayson @ Artistic Group",
            vendor_mode="jayson",
            unit_price=0, total_price=0,
            pricing_model="N/A", formula="N/A",
            available=False, error=str(e),
        ))

    # ── 2. Zak / SIGN WORKS ─────────────────────────────────────────
    try:
        zak = plugins[VendorMode.ZAK]
        mat_z = zak.resolve_material(material_name, thickness or None)
        if mat_z:
            # Zak: substrate × 2 + labor
            substrate = mat_z.wholesale_cost_per_sheet
            sw, sh = mat_z.sheet_size
            # Grid nesting
            across = int(sw // width) if width <= sw else 0
            down = int(sh // height) if height <= sh else 0
            across_r = int(sw // height) if height <= sw else 0
            down_r = int(sh // width) if width <= sh else 0
            pps = max(across * down, across_r * down_r, 1)
            substrate_per_unit = round((substrate * 2) / pps, 2)
            labor = zak.compute_labor_cost(
                needs_cut=("dibond" in material_name.lower())
            )
            labor_hours = zak.get_standard_labor_hours(
                needs_cut=("dibond" in material_name.lower())
            )
            labor_per_unit = round(labor, 2)
            unit = round(substrate_per_unit + labor_per_unit, 2)
            vendors.append(VendorQuote(
                vendor_name="SIGN WORKS (Zak)",
                vendor_mode="zak",
                unit_price=unit,
                total_price=round(unit * quantity, 2),
                pricing_model="Substrate × 2 + Labor ($88.50/hr)",
                formula=f"( ${substrate:.2f} × 2 ) / {pps} + ${labor:.2f} labor = ${unit:.2f}",
                breakdown={
                    "substrate_cost": substrate,
                    "substrate_markup": "100% (×2)",
                    "labor_hours": labor_hours,
                    "shop_rate": zak.get_shop_rate(),
                    "labor_total": labor,
                    "pieces_per_sheet": pps,
                    "sheet_size": f"{sw:.0f}×{sh:.0f}\"",
                    "substrate_per_unit": substrate_per_unit,
                    "labor_per_unit": labor_per_unit,
                },
            ))
        else:
            vendors.append(VendorQuote(
                vendor_name="SIGN WORKS (Zak)",
                vendor_mode="zak",
                unit_price=0, total_price=0,
                pricing_model="N/A", formula="N/A",
                available=False,
                notes=f"Material '{material_name}' not in Zak's database",
            ))
    except Exception as e:
        vendors.append(VendorQuote(
            vendor_name="SIGN WORKS (Zak)",
            vendor_mode="zak",
            unit_price=0, total_price=0,
            pricing_model="N/A", formula="N/A",
            available=False, error=str(e),
        ))

    # ── 3. Square Signs (competitor benchmark) ───────────────────────
    try:
        from plugins.square_signs import calculate as ss_calculate
        # Map material name to Square Signs key
        nl = material_name.lower()
        ss_key = "foam_board"  # default
        for kw, key in {
            "banner": "vinyl_banner_1sided",
            "foam": "foam_board",
            "dibond": "dibond",
            "aluminum": "dibond",
            "coroplast": "coroplast",
            "coro": "coroplast",
            "pvc": "pvc",
            "sintra": "pvc",
            "styrene": "styrene",
            "acrylic": "pvc",  # closest proxy
        }.items():
            if kw in nl:
                ss_key = key
                break

        if double_sided and ss_key == "vinyl_banner_1sided":
            ss_key = "vinyl_banner_2sided"

        result = ss_calculate(width, height, ss_key, quantity, double_sided)
        if "error" not in result:
            vendors.append(VendorQuote(
                vendor_name="Square Signs (Competitor)",
                vendor_mode="square_signs",
                unit_price=result["unit_price"],
                total_price=result["total_price"],
                pricing_model="Base + Rate × Area (linear, no volume discount)",
                formula=result["formula"],
                breakdown={
                    "base": result["base"],
                    "rate_per_sqft": result["rate"],
                    "sqft": result["sqft"],
                    "note": "If beating this price, you're competitive on value",
                },
                notes="No volume discounts. Free shipping baked into rate." if result["total_price"] >= 99 else "",
            ))
        else:
            vendors.append(VendorQuote(
                vendor_name="Square Signs (Competitor)",
                vendor_mode="square_signs",
                unit_price=0, total_price=0,
                pricing_model="N/A", formula="N/A",
                available=False,
                notes=f"No pricing for '{material_name}' available",
            ))
    except Exception as e:
        vendors.append(VendorQuote(
            vendor_name="Square Signs (Competitor)",
            vendor_mode="square_signs",
            unit_price=0, total_price=0,
            pricing_model="N/A", formula="N/A",
            available=False, error=str(e),
        ))

    # ── 4. Market Default (industry benchmark) ──────────────────────
    try:
        market = plugins[VendorMode.MARKET]
        mat_m = market.resolve_material(material_name, thickness or None)
        if mat_m:
            from engine.types import MaterialTier
            # Market uses tier-based pricing with minimum bed cost
            tier_mult = {MaterialTier.COMMODITY: 0.35, MaterialTier.MID_RANGE: 0.45, MaterialTier.PREMIUM: 0.55}
            margin = tier_mult.get(mat_m.tier, 0.40)
            # Material + 30% upcharge + minimum machine/setup cost per sheet
            MIN_BED = 50.00  # Minimum machine+setup cost for any order
            base_cost = mat_m.wholesale_cost_per_sheet * 1.30 + MIN_BED
            sw, sh = mat_m.sheet_size
            # Grid nesting
            across = int(sw // width) if width <= sw else 0
            down = int(sh // height) if height <= sh else 0
            across_r = int(sw // height) if height <= sw else 0
            down_r = int(sh // width) if width <= sh else 0
            pps = max(across * down, across_r * down_r, 1)
            cost_per_unit = base_cost / pps
            retail = round(cost_per_unit / (1 - margin), 2)
            vendors.append(VendorQuote(
                vendor_name="Industry Market Rate",
                vendor_mode="market",
                unit_price=retail,
                total_price=round(retail * quantity, 2),
                pricing_model=f"{mat_m.tier.value} tier × {int(margin*100)}% margin, ${MIN_BED:.0f} min bed cost",
                formula=f"( ${mat_m.wholesale_cost_per_sheet:.2f} × 1.30 + $50 ) / {pps} / (1-{int(margin*100)}%) = ${retail:.2f}",
                breakdown={
                    "material_tier": mat_m.tier.value,
                    "margin_target": int(margin * 100),
                    "material_cost": mat_m.wholesale_cost_per_sheet,
                    "min_bed_cost": MIN_BED,
                    "sheet_cost": round(base_cost, 2),
                    "pieces_per_sheet": pps,
                    "cost_per_unit": round(cost_per_unit, 2),
                    "retail_price": retail,
                    "note": "Industry benchmark floor — minimum viable price from NYC metro data",
                },
            ))
        else:
            vendors.append(VendorQuote(
                vendor_name="Industry Market Rate",
                vendor_mode="market",
                unit_price=0, total_price=0,
                pricing_model="N/A", formula="N/A",
                available=False,
                notes=f"No market benchmark for '{material_name}'",
            ))
    except Exception as e:
        vendors.append(VendorQuote(
            vendor_name="Industry Market Rate",
            vendor_mode="market",
            unit_price=0, total_price=0,
            pricing_model="N/A", formula="N/A",
            available=False, error=str(e),
        ))

    # ── Build comparison ─────────────────────────────────────────────
    available_vendors = [v for v in vendors if v.available and v.unit_price > 0]
    if available_vendors:
        best = min(available_vendors, key=lambda v: v.unit_price)
        avg = round(sum(v.unit_price for v in available_vendors) / len(available_vendors), 2)
        prices = sorted(v.unit_price for v in available_vendors)
        price_range = f"${prices[0]:.2f} – ${prices[-1]:.2f}"
    else:
        best = None
        avg = 0.0
        price_range = "N/A"

    return ComparisonResult(
        job={
            "material": material_name,
            "thickness": thickness or None,
            "dimensions": f"{width:.0f}″ × {height:.0f}″",
            "area_sqft": round(area_sqft, 2),
            "quantity": quantity,
            "double_sided": double_sided,
        },
        vendors=vendors,
        best_price=best,
        average_price=avg,
        price_range=price_range,
        generated_at=generated_at,
        comparison_id=comparison_id,
    )
