#!/usr/bin/env python3
"""Print Broker Quote Web UI — FastAPI app on port 10281"""

import sys, json, copy
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from engine.types import (
    FinishType, RushTier, VendorMode, BHRProfile,
)
from engine.costing import compute_vendor_cost
from engine.nesting import maxrects_bssf
from engine.surcharges import compute_surcharges, load_config as load_surcharge_config
from engine.margin import apply_margin, competitive_check
from engine.vendors import load_plugins, resolve_material
from engine.output import format_terminal, format_json as format_quote_json
from engine.benchmarks import load_benchmarks

ACUITY_PRIME_BHR = BHRProfile(
    machine_name="Fujifilm Acuity Prime",
    bhr=100.0,
    print_time_per_sheet_min=5.0,
    setup_time_per_sheet_min=2.0,
)

app = FastAPI(title="Print Broker Quote Engine")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Zak Quote Handler ───────────────────────────────────────────────


async def _quote_zak(material_name, thickness, width, height, quantity,
                     double_sided, rush_tier, contour_cut, contour_inches,
                     vdp_records, margin_override, volume_discount_override,
                     design_hours, laminate_hours, apply_hours,
                     quote_id, now):
    """Generate a quote using Zak's pricing model.

    Zak's formula:
    - Substrate cost × 100% markup (×2)
    - Labor: total hours × $88.50 shop rate
    - Vinyl/print: $1.05/sqft with margin
    - Plus broker margin on top
    """
    from plugins.zak import ZakPlugin
    from engine.types import Rect

    try:
        zak = ZakPlugin()
        mat = zak.resolve_material(material_name, thickness or None)
        if mat is None:
            return JSONResponse({"error": f"Material '{material_name}' not found in Zak's database"}, status_code=400)

        # ── Nesting (simple grid calc — Zak's pricing is per-sign) ──
        def _grid_pps(pw, ph, sw, sh):
            """Simple grid nesting: max pieces fitting on sheet, tries rotation."""
            across = int(sw // pw) if pw <= sw else 0
            down = int(sh // ph) if ph <= sh else 0
            pps = across * down
            # Try rotated
            across_r = int(sw // ph) if ph <= sw else 0
            down_r = int(sh // pw) if pw <= sh else 0
            pps_r = across_r * down_r
            return max(pps, pps_r) if max(pps, pps_r) > 0 else 1

        sw, sh = mat.sheet_size
        pps = _grid_pps(width, height, sw, sh)
        sheets_needed = max(1, (quantity + pps - 1) // pps)
        util = round((pps * width * height) / (sw * sh) * 100, 1) if pps > 0 else 0

        # ── Substrate: cost × 2 ──
        substrate_cost = mat.wholesale_cost_per_sheet
        marked_up_substrate = round(substrate_cost * 2, 2)
        substrate_markup_amount = marked_up_substrate - substrate_cost
        substrate_per_unit = round(marked_up_substrate / pps, 2)

        # ── Labor ──
        needs_cut = contour_cut or ("dibond" in material_name.lower())
        
        # Copy and apply hour overrides if provided (higher than defaults)
        import copy as _copy
        zak._config["labor_tasks"] = _copy.deepcopy(
            [t for t in zak._config.get("_base_labor_tasks", zak._config.get("labor_tasks", []))]
        )
        # Store base tasks on first call
        if "_base_labor_tasks" not in zak._config:
            zak._config["_base_labor_tasks"] = _copy.deepcopy(zak._config["labor_tasks"])
        
        if design_hours is not None:
            for t in zak._config.get("labor_tasks", []):
                if "design" in t["name"].lower() and not t.get("conditional"):
                    t["hours"] = max(t["hours"], design_hours)
        if laminate_hours is not None:
            for t in zak._config.get("labor_tasks", []):
                if "laminate" in t["name"].lower() and not t.get("conditional"):
                    t["hours"] = max(t["hours"], laminate_hours)
        if apply_hours is not None:
            for t in zak._config.get("labor_tasks", []):
                if "apply" in t["name"].lower() and not t.get("conditional"):
                    t["hours"] = max(t["hours"], apply_hours)
        
        labor_cost = zak.compute_labor_cost(needs_cut=needs_cut)
        labor_hours = zak.get_standard_labor_hours(needs_cut=needs_cut)

        # ── Vinyl/print consumable (if applicable) ──
        vinyl_config = zak.get_vinyl_config()
        consumable_cost = 0.0
        consumable_detail = None
        if vinyl_config and ("vinyl" in material_name.lower()):
            sqft_cost = vinyl_config.get("sqft_cost", 1.05)
            margin_target_vinyl = vinyl_config.get("margin_target", 0.55)
            waste_sqft = vinyl_config.get("waste_sqft", 3)
            area_sqft = (width * height) / 144  # convert sq inches to sq ft
            billed_sqft = area_sqft + waste_sqft
            material_total = billed_sqft * sqft_cost
            # Zak's 55% margin → price = cost / (1 - margin)
            consumable_cost = round(material_total / (1 - margin_target_vinyl), 2)
            consumable_detail = {
                "sqft_cost": sqft_cost,
                "area_sqft": round(area_sqft, 1),
                "waste_sqft": waste_sqft,
                "billed_sqft": billed_sqft,
                "raw_material_cost": round(material_total, 2),
                "margin_target": margin_target_vinyl * 100,
            }

        # ── Nesting already computed above (pps, sheets_needed, util) ──
        # Substrate cost per unit
        substrate_per_unit = round(marked_up_substrate / pps, 2)
        labor_per_unit = round(labor_cost, 2)  # labor is per-job in Zak's model
        consumable_per_unit = round(consumable_cost, 2)

        vendor_unit_cost = round(substrate_per_unit + labor_per_unit + consumable_per_unit, 2)
        vendor_total = round(vendor_unit_cost * quantity, 2)

        # ── Zak's price IS the final price (no broker margin) ──
        retail_unit = vendor_unit_cost
        retail_total = vendor_total
        broker_fee = 0.0
        actual_margin = 0.0
        margin_pct_display = 0.0

    except Exception as e:
        import traceback
        return JSONResponse({"error": str(e), "traceback": traceback.format_exc()}, status_code=500)

    result = {
        "quote_id": quote_id,
        "generated_at": now,
        "vendor": "Zak",
        "material": {
            "name": mat.name,
            "thickness": mat.thickness,
            "tier": mat.tier.value,
            "wholesale_cost": substrate_cost,
            "upcharge_pct": 100,
            "upcharge_amount": round(substrate_markup_amount, 2),
            "sheet_w": mat.sheet_size[0],
            "sheet_h": mat.sheet_size[1],
        },
        "job": {
            "width": width, "height": height, "quantity": quantity,
            "double_sided": double_sided, "rush": rush_tier,
            "contour_cut": contour_cut, "contour_inches": contour_inches,
            "vdp_records": vdp_records,
        },
        "vendor_cost": {
            "machine_cost": 0,
            "total_per_sheet": marked_up_substrate,
            "pieces_per_sheet": pps,
            "sheets_needed": sheets_needed,
            "utilization": min(util, 100.0),
            "unit_cost": vendor_unit_cost,
            "total": vendor_total,
            "zak_breakdown": {
                "substrate_per_unit": substrate_per_unit,
                "substrate_markup": "100% (×2)",
                "labor_per_unit": labor_per_unit,
                "labor_hours": labor_hours,
                "shop_rate": zak.get_shop_rate(),
                "consumable_per_unit": consumable_per_unit,
            },
        },
        "surcharges": {
            "contour_cut": 0,
            "rush_premium": 0,
            "volume_discount": 0
        },
        "retail": {
            "unit_price": retail_unit,
            "total": retail_total,
            "broker_fee": 0,
            "margin_pct": 0,
            "margin_target": 0,
            "margin_tier": "none — Zak direct pricing"
        },
        "formula": {
            "nesting": {
                "sheet_size": f"{mat.sheet_size[0]:.0f}×{mat.sheet_size[1]:.0f}\"",
                "pieces": pps,
                "utilization": min(util, 100.0),
                "util_calc": f"{pps} × {width:.0f} × {height:.0f} / ({mat.sheet_size[0]:.0f} × {mat.sheet_size[1]:.0f})",
                "sheets_needed": sheets_needed,
            },
            "zak_pricing": {
                "substrate": {
                    "wholesale": substrate_cost,
                    "markup": "× 100%",
                    "marked_up": marked_up_substrate,
                    "per_unit": substrate_per_unit,
                },
                "labor": {
                    "hours": labor_hours,
                    "rate": zak.get_shop_rate(),
                    "total": labor_cost,
                    "tasks": [
                        {"task": t["name"], "hours": t["hours"]}
                        for t in zak._config.get("labor_tasks", [])
                        if not t.get("conditional") or needs_cut
                    ],
                },
                "consumables": consumable_detail,
                "zak_total_per_unit": vendor_unit_cost,
            },
        },
        "benchmarks": {},
    }
    return result


# ── API ─────────────────────────────────────────────────────────────

@app.get("/api/materials")
async def list_materials(vendor: str = "jayson"):
    """Return all available materials with tiers and costs for a vendor."""
    plugins = load_plugins()
    
    if vendor == "zak":
        plugin = plugins.get(VendorMode.ZAK)
    else:
        plugin = plugins.get(VendorMode.JAYSON)
    
    if not plugin:
        return JSONResponse({"materials": []})
    mats = []
    for m in plugin.list_materials():
        mats.append({
            "name": m.name,
            "thickness": m.thickness,
            "wholesale_cost": m.wholesale_cost_per_sheet,
            "tier": m.tier.value,
            "display": f"{m.name} ({m.thickness}) — ${m.wholesale_cost_per_sheet:.2f}/sheet" if m.thickness else f"{m.name} — ${m.wholesale_cost_per_sheet:.2f}",
        })
    return {"materials": mats}


@app.get("/api/quote")
async def generate_quote(
    material_name: str = Query(...),
    thickness: str = Query(""),
    width: float = Query(...),
    height: float = Query(...),
    quantity: int = Query(...),
    double_sided: bool = Query(False),
    rush_tier: str = Query("standard"),
    contour_cut: bool = Query(False),
    contour_inches: float = Query(0.0),
    vdp_records: int = Query(0),
    margin_override: float | None = Query(None),
    volume_discount_override: float | None = Query(None),
    vendor: str = Query("jayson"),
    design_hours: float | None = Query(None, ge=0, alias="design_hours"),
    laminate_hours: float | None = Query(None, ge=0, alias="laminate_hours"),
    apply_hours: float | None = Query(None, ge=0, alias="apply_hours"),
):
    """Generate a quote for specified vendor."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    quote_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    if vendor == "zak":
        return await _quote_zak(material_name, thickness, width, height, quantity,
                                double_sided, rush_tier, contour_cut, contour_inches,
                                vdp_records, margin_override, volume_discount_override,
                                design_hours, laminate_hours, apply_hours,
                                quote_id, now)

    try:
        plugins = load_plugins()
        mat = resolve_material(material_name, thickness or None, VendorMode.JAYSON, plugins)
        if mat is None:
            mat = resolve_material(material_name, thickness or None, VendorMode.MARKET, plugins)
        if mat is None:
            return JSONResponse({"error": f"Material '{material_name}' not found"}, status_code=400)

        plugin = plugins[VendorMode.JAYSON]
        upcharge_pct = plugin.get_material_upcharge_pct()
        bed_override = plugin.get_bed_price(mat, width, height, quantity)

        finish_types = [FinishType.CONTOUR_CUT] if contour_cut else []
        rush = RushTier(rush_tier)

        vendor_cost = compute_vendor_cost(
            material=mat, width=width, height=height, quantity=quantity,
            double_sided=double_sided, bhr_profile=ACUITY_PRIME_BHR,
            nesting_fn=maxrects_bssf, material_upcharge_pct=upcharge_pct,
            bed_price_override=bed_override,
        )

        _config = copy.deepcopy(load_surcharge_config())
        surcharges = compute_surcharges(
            finish_types=finish_types, rush_tier=rush, vdp_records=vdp_records,
            contour_cut_linear_inches=contour_inches, quantity=quantity, config=_config,
        )

        if volume_discount_override is not None:
            surcharges.volume_discount_pct = volume_discount_override

        retail_unit, retail_total, broker_fee, actual_margin = apply_margin(
            vendor_unit_cost=vendor_cost.vendor_unit_cost, quantity=quantity,
            material_tier=mat.tier, surcharges=surcharges, override_margin_pct=margin_override,
        )

        benchmarks = load_benchmarks()
        _, comparison = competitive_check(
            retail_unit=retail_unit, material_name=mat.name,
            width=width, height=height, benchmarks=benchmarks,
        )

        sc = vendor_cost.sheet_cost
        bed_label = f"$200.00 (Jayson's Acuity Prime bed price)"
        material_up_label = f"${sc.material_cost:.2f} × 1.{sc.material_upcharge_pct*100:.0f}"
        pps_label = f"{vendor_cost.pieces_per_sheet} pieces on {mat.sheet_size[0]:.0f}×{mat.sheet_size[1]:.0f}\" sheet"
        margin_target = margin_override if margin_override else 0.20
        margin_pct_display = margin_target * 100
        margin_tier_name = "override" if margin_override else f"auto ({mat.tier.value})"
        vol_disc = surcharges.volume_discount_pct if volume_discount_override is not None else (0.15 if 11 <= quantity <= 50 else (0.25 if 51 <= quantity <= 200 else (0.35 if quantity >= 201 else 0)))
    except Exception as e:
        import traceback
        return JSONResponse({"error": str(e), "traceback": traceback.format_exc()}, status_code=500)

    return {
        "quote_id": quote_id,
        "generated_at": now,
        "vendor": "Jayson @ Artistic Group",
        "material": {
            "name": mat.name,
            "thickness": mat.thickness,
            "tier": mat.tier.value,
            "wholesale_cost": sc.material_cost,
            "upcharge_pct": sc.material_upcharge_pct * 100,
            "upcharge_amount": round(sc.material_upcharge_amount - sc.material_cost, 2),
            "sheet_w": mat.sheet_size[0],
            "sheet_h": mat.sheet_size[1],
        },
        "job": {
            "width": width, "height": height, "quantity": quantity,
            "double_sided": double_sided, "rush": rush_tier,
            "contour_cut": contour_cut, "contour_inches": contour_inches,
            "vdp_records": vdp_records,
        },
        "vendor_cost": {
            "machine_cost": sc.machine_cost,
            "total_per_sheet": sc.total_per_sheet,
            "pieces_per_sheet": vendor_cost.pieces_per_sheet,
            "sheets_needed": vendor_cost.sheets_needed,
            "utilization": min(round(vendor_cost.utilization * 100, 1), 100.0),
            "unit_cost": vendor_cost.vendor_unit_cost,
            "total": vendor_cost.vendor_total,
        },
        "surcharges": {
            "contour_cut": surcharges.contour_cut_cost,
            "rush_premium": surcharges.rush_multiplier * 100,
            "volume_discount": surcharges.volume_discount_pct * 100,
        },
        "retail": {
            "unit_price": retail_unit,
            "total": retail_total,
            "broker_fee": broker_fee,
            "margin_pct": actual_margin,
            "margin_target": margin_pct_display,
            "margin_tier": margin_tier_name,
        },
        "formula": {
            "nesting": {
                "sheet_size": "96×48\"",
                "pieces": vendor_cost.pieces_per_sheet,
                "utilization": min(round(vendor_cost.utilization * 100, 1), 100.0),
                "util_calc": f"{vendor_cost.pieces_per_sheet} × {width:.0f} × {height:.0f} / (96 × 48)",
                "sheets_needed": vendor_cost.sheets_needed,
            },
            "vendor_cost": {
                "wholesale": sc.material_cost,
                "upcharge_pct": sc.material_upcharge_pct * 100,
                "upcharge_calc": f"${sc.material_cost:.2f} × {1+sc.material_upcharge_pct:.2f}",
                "upcharge_amount": sc.material_upcharge_amount,
                "bed_price": sc.machine_cost,
                "bed_label": "Jayson's fixed bed price ($200)",
                "total_per_sheet": sc.total_per_sheet,
                "total_calc": f"${sc.material_upcharge_amount:.2f} + ${sc.machine_cost:.2f}",
                "double_sided_add": f"+${sc.bed_cost * 0.5:.2f}" if double_sided else None,
                "unit_cost": vendor_cost.vendor_unit_cost,
                "unit_calc": f"${sc.total_per_sheet:.2f} / {vendor_cost.pieces_per_sheet}",
            },
            "margin": {
                "base": vendor_cost.vendor_unit_cost,
                "surcharge_per_unit": 0,
                "target_margin": margin_pct_display,
                "tier": margin_tier_name,
                "base_retail": round(vendor_cost.vendor_unit_cost / (1 - margin_target), 2),
                "base_calc": f"(${vendor_cost.vendor_unit_cost:.2f}) / (1 - {margin_pct_display:.0f}%)",
                "rush_mult": surcharges.rush_multiplier,
                "volume_discount": vol_disc * 100,
                "nyc_mult": 1.0,
            },
        },
        "benchmarks": comparison,
    }


from engine.compare import compare_all


@app.get("/api/compare")
async def compare_vendors(
    material_name: str = Query(...),
    thickness: str = Query(""),
    width: float = Query(...),
    height: float = Query(...),
    quantity: int = Query(1),
    double_sided: bool = Query(False),
):
    """
    Run a single job through ALL vendors and return side-by-side pricing.
    No auth required — pure GET with query params.
    """
    result = compare_all(
        material_name=material_name,
        width=width,
        height=height,
        quantity=quantity,
        thickness=thickness,
        double_sided=double_sided,
    )

    # Build JSON-safe response
    vendors_json = []
    for v in result.vendors:
        vendors_json.append({
            "vendor": v.vendor_name,
            "mode": v.vendor_mode,
            "unit_price": v.unit_price,
            "total_price": v.total_price,
            "available": v.available,
            "pricing_model": v.pricing_model,
            "formula": v.formula,
            "breakdown": v.breakdown,
            "notes": v.notes,
            "error": v.error,
        })

    return {
        "comparison_id": result.comparison_id,
        "generated_at": result.generated_at,
        "job": result.job,
        "summary": {
            "best_price": {
                "vendor": result.best_price.vendor_name if result.best_price else None,
                "unit_price": result.best_price.unit_price if result.best_price else None,
            },
            "average_price": result.average_price,
            "price_range": result.price_range,
        },
        "vendors": vendors_json,
    }


# ── Frontend ────────────────────────────────────────────────────────

FRONTEND = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Print Broker Quote</title>
<base href="/quote/">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: 'Inter', sans-serif;
  background: #0d1117; color: #d1d5db;
  min-height: 100vh;
  display: flex; align-items: flex-start; justify-content: center;
  padding: 40px 20px;
}
.container {
  max-width: 960px; width: 100%;
}
header {
  text-align: center; margin-bottom: 40px;
}
header h1 {
  font-family: 'JetBrains Mono', monospace;
  font-size: 28px; font-weight: 700; letter-spacing: 1px;
  color: #d4af37; text-transform: uppercase;
}
header p { color: #6b7280; font-size: 14px; margin-top: 4px; }

.card {
  background: #161b22; border-radius: 12px;
  border: 1px solid #21262d; padding: 28px;
  margin-bottom: 20px;
}
.card h2 {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px; font-weight: 600; letter-spacing: 1.5px;
  color: #d4af37; text-transform: uppercase;
  margin-bottom: 20px; padding-bottom: 10px;
  border-bottom: 1px solid #21262d;
}

.grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
.grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }

.field label {
  display: block; font-size: 11px; font-weight: 600;
  letter-spacing: 0.5px; text-transform: uppercase;
  color: #8b949e; margin-bottom: 6px;
}
.field select, .field input {
  width: 100%; padding: 10px 12px;
  background: #0d1117; color: #d1d5db;
  border: 1px solid #30363d; border-radius: 6px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 14px; outline: none; transition: border-color 0.2s;
}
.field select:focus, .field input:focus {
  border-color: #d4af37;
}
.field select { cursor: pointer; }
.field input[type="number"] { -moz-appearance: textfield; }

.toggle-row { display: flex; gap: 20px; align-items: center; }
.toggle { display: flex; align-items: center; gap: 8px; cursor: pointer; }
.toggle input { display: none; }
.toggle-slider {
  width: 40px; height: 22px; background: #30363d; border-radius: 11px;
  position: relative; transition: 0.2s; flex-shrink: 0;
}
.toggle-slider::after {
  content: ''; position: absolute;
  width: 16px; height: 16px; background: #8b949e; border-radius: 50%;
  top: 3px; left: 3px; transition: 0.2s;
}
.toggle input:checked + .toggle-slider { background: #d4af37; }
.toggle input:checked + .toggle-slider::after {
  background: #0d1117; left: 21px;
}
.toggle span { font-size: 13px; color: #d1d5db; }

.btn {
  width: 100%; padding: 14px; margin-top: 20px;
  background: #d4af37; color: #0d1117;
  border: none; border-radius: 8px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 15px; font-weight: 700; letter-spacing: 1px;
  cursor: pointer; transition: all 0.2s; text-transform: uppercase;
}
.btn:hover { background: #e5c45a; }
.btn:disabled { opacity: 0.4; cursor: not-allowed; }

/* Results */
#result { display: none; }
#result.visible { display: block; }

.stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 24px; }
.stat {
  background: #0d1117; border-radius: 8px; padding: 16px; text-align: center;
  border: 1px solid #21262d;
}
.stat .value {
  font-family: 'JetBrains Mono', monospace;
  font-size: 22px; font-weight: 700; color: #d4af37;
}
.stat .label { font-size: 10px; color: #8b949e; text-transform: uppercase; letter-spacing: 0.5px; margin-top: 4px; }
.stat.highlight { border-color: #d4af37; background: #1a1f2e; }

.breakdown-table { width: 100%; border-collapse: collapse; margin-bottom: 16px; }
.breakdown-table td {
  padding: 8px 12px; font-size: 14px;
  border-bottom: 1px solid #21262d;
}
.breakdown-table td:last-child {
  text-align: right; font-family: 'JetBrains Mono', monospace; font-weight: 600;
}
.breakdown-table .total td { font-size: 16px; font-weight: 700; color: #d4af37; border-top: 2px solid #d4af37; }
.breakdown-table .sub td { color: #8b949e; font-size: 13px; }

.benchmark { display: flex; justify-content: space-between; padding: 6px 0; font-size: 14px; border-bottom: 1px solid #21262d; }
.benchmark .name { color: #d1d5db; }
.benchmark .price { font-family: 'JetBrains Mono', monospace; color: #d4af37; font-weight: 600; }
.benchmark .yours { color: #22c55e; }

.loading { text-align: center; padding: 40px; color: #8b949e; }
.loading .spinner {
  width: 32px; height: 32px; border: 3px solid #30363d;
  border-top: 3px solid #d4af37; border-radius: 50%;
  animation: spin 0.8s linear infinite; margin: 0 auto 12px;
}
@keyframes spin { to { transform: rotate(360deg); } }

.error { background: #3b1a1a; border: 1px solid #8b3a3a; border-radius: 8px; padding: 16px; color: #f87171; font-size: 14px; }

.hidden { display: none; }
.contour-field { transition: all 0.2s; }
.scrap-x-btn { background: none; border: none; color: #484f58; cursor: pointer; font-size: 14px; padding: 0 4px; line-height: 1; }
.scrap-x-btn:hover { color: #f87171; }
.scrap-ping-btn { background: none; border: none; color: #8b949e; cursor: pointer; font-size: 12px; padding: 0 4px; line-height: 1; }
.scrap-ping-btn:hover { color: #d4af37; }
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>⏺ Quote Engine</h1>
    <p>Kyle's Print Broker — <span id="vendorTag">Jayson</span></p>
  </header>

  <div class="card">
    <h2>Job Specs</h2>

    <div class="field" style="margin-bottom:12px;">
        <label>Vendor</label>
        <select id="vendor" onchange="onVendorChange()">
          <option value="jayson">Jayson @ Artistic Group</option>
          <option value="zak">Zak</option>
        </select>
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>Material</label>
        <select id="material"><option value="">Loading...</option></select>
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>Width (inches)</label>
        <input type="number" id="width" value="24" min="1" step="0.5">
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>Height (inches)</label>
        <input type="number" id="height" value="36" min="1" step="0.5">
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>Quantity</label>
        <input type="number" id="qty" value="50" min="1" step="1">
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>Rush</label>
        <select id="rush">
          <option value="standard">Standard</option>
          <option value="three_day">3-Day</option>
          <option value="two_day">2-Day</option>
          <option value="next_day">Next Day</option>
          <option value="same_day">Same Day</option>
        </select>
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>VDP Records</label>
        <input type="number" id="vdp" value="0" min="0" step="1">
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>Margin % (auto)</label>
        <input type="number" id="margin" placeholder="auto" min="5" max="30" step="0.5">
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>Volume Discount % (manual)</label>
        <input type="number" id="volDiscount" placeholder="auto" min="0" max="50" step="0.5">
      </div>

      <!-- Zak-specific labor overrides -->
      <div id="zakLaborFields" class="hidden">
        <div style="margin-top:16px;margin-bottom:12px;padding:12px 0;border-top:1px solid #21262d;">
          <h2 style="font-size:11px;color:#8b949e;margin-bottom:12px;border:none;padding:0;">Zak — Labor Hour Overrides</h2>
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;">
            <div class="field">
              <label>Design Time (default 0.5h)</label>
              <input type="number" id="designHours" placeholder="0.5" min="0" step="0.25">
            </div>
            <div class="field">
              <label>Lamination (default 0.25h)</label>
              <input type="number" id="laminateHours" placeholder="0.25" min="0" step="0.25">
            </div>
            <div class="field">
              <label>Apply (default 0.25h)</label>
              <input type="number" id="applyHours" placeholder="0.25" min="0" step="0.25">
            </div>
          </div>
        </div>
      </div>

    <div class="toggle-row" style="margin-top:16px;">
      <label class="toggle">
        <input type="checkbox" id="doubleSided">
        <span class="toggle-slider"></span>
        <span>Double-Sided</span>
      </label>
      <label class="toggle">
        <input type="checkbox" id="contourCut">
        <span class="toggle-slider"></span>
        <span>Contour Cut</span>
      </label>
      <div class="field contour-field hidden" id="contourField" style="width:160px;">
        <label>Linear Inches</label>
        <input type="number" id="contourInches" value="60" min="0" step="1">
      </div>
    </div>

    <button class="btn" id="generateBtn" onclick="generateQuote()">Generate Quote</button>
  </div>

  <div id="result">
    <div class="card">
      <h2>Quote</h2>
      <div class="stat-grid" id="stats"></div>

      <h2 style="margin-top:20px;">Vendor Cost Breakdown</h2>
      <table class="breakdown-table" id="costTable"></table>

      <h2 style="margin-top:20px;">Your Sell Price</h2>
      <table class="breakdown-table" id="sellTable"></table>

      <div id="benchmarks" style="margin-top:16px;"></div>
    </div>
  </div>
</div>

<script>
let materials = [];
let currentVendor = 'jayson';

async function onVendorChange() {
  currentVendor = document.getElementById('vendor').value;
  document.getElementById('vendorTag').textContent = currentVendor === 'jayson' ? 'Jayson @ Artistic Group' : 'Zak';
  document.getElementById('result').classList.remove('visible');
  // Show Zak labor override fields when Zak is selected
  document.getElementById('zakLaborFields').classList.toggle('hidden', currentVendor !== 'zak');
  await loadMaterials(currentVendor);
}

async function loadMaterials(vendor) {
  vendor = vendor || 'jayson';
  try {
    const r = await fetch(`api/materials?vendor=${vendor}`);
    const data = await r.json();
    materials = data.materials;
    const sel = document.getElementById('material');
    sel.innerHTML = materials.map(m =>
      `<option value="${m.name}|${m.thickness || ''}">${m.display}</option>`
    ).join('');
    if (materials.length === 0) {
      sel.innerHTML = '<option value="">No materials for this vendor</option>';
    }
  } catch(e) {
    document.getElementById('material').innerHTML = '<option value="">Error loading materials</option>';
  }
}

document.getElementById('contourCut').addEventListener('change', function() {
  document.getElementById('contourField').classList.toggle('hidden', !this.checked);
});

async function generateQuote() {
  const btn = document.getElementById('generateBtn');
  btn.disabled = true;
  btn.textContent = 'Generating...';

  const matVal = document.getElementById('material').value;
  const matParts = matVal.split('|');
  const params = new URLSearchParams({
    material_name: matParts[0],
    thickness: matParts[1] || '',
    width: document.getElementById('width').value,
    height: document.getElementById('height').value,
    quantity: document.getElementById('qty').value,
    double_sided: document.getElementById('doubleSided').checked,
    rush_tier: document.getElementById('rush').value,
    contour_cut: document.getElementById('contourCut').checked,
    contour_inches: document.getElementById('contourInches').value || '0',
    vdp_records: document.getElementById('vdp').value || '0',
    vendor: currentVendor,
    nyc: '1.0',
  });

  const margin = document.getElementById('margin').value;
  if (margin) params.set('margin_override', (parseFloat(margin) / 100).toString());

  const volDisc = document.getElementById('volDiscount').value;
  if (volDisc) params.set('volume_discount_override', (parseFloat(volDisc) / 100).toString());

  // Zak labor hour overrides
  const dh = document.getElementById('designHours').value;
  if (dh) params.set('design_hours', dh);
  const lh = document.getElementById('laminateHours').value;
  if (lh) params.set('laminate_hours', lh);
  const ah = document.getElementById('applyHours').value;
  if (ah) params.set('apply_hours', ah);

  try {
    const r = await fetch('api/quote?' + params.toString());
    const data = await r.json();

    if (data.error) {
      document.getElementById('result').classList.remove('visible');
      document.getElementById('result').innerHTML = `<div class="card"><div class="error">${data.error}</div></div>`;
      document.getElementById('result').classList.add('visible');
      return;
    }

    showResult(data);
  } catch(e) {
    document.getElementById('result').innerHTML = `<div class="card"><div class="error">Connection error: ${e.message}</div></div>`;
    document.getElementById('result').classList.add('visible');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Generate Quote';
  }
}

function showResult(d) {
  document.getElementById('result').classList.add('visible');
  const isZak = d.vendor === 'Zak';

  // Stats row
  if (isZak) {
    document.getElementById('stats').innerHTML = `
      <div class="stat highlight">
        <div class="value">$${d.retail.unit_price.toFixed(2)}</div>
        <div class="label">Zak's Unit Price</div>
      </div>
      <div class="stat">
        <div class="value">$${d.retail.total.toFixed(2)}</div>
        <div class="label">Total</div>
      </div>
    `;
  } else {
    document.getElementById('stats').innerHTML = `
      <div class="stat highlight">
        <div class="value">$${d.retail.unit_price.toFixed(2)}</div>
        <div class="label">Unit Price</div>
      </div>
      <div class="stat">
        <div class="value">$${d.retail.total.toFixed(2)}</div>
        <div class="label">Total</div>
      </div>
      <div class="stat">
        <div class="value">$${d.retail.broker_fee.toFixed(2)}</div>
        <div class="label">Broker Fee</div>
      </div>
      <div class="stat">
        <div class="value">${d.retail.margin_pct.toFixed(1)}%</div>
        <div class="label">Margin</div>
      </div>
    `;
  }

  // Cost breakdown
  const vc = d.vendor_cost, sc = d.sheet_cost || {};
  document.getElementById('costTable').innerHTML = `
    <tr><td>Material (wholesale)</td><td>$${d.material.wholesale_cost.toFixed(2)}</td></tr>
    <tr><td>Wholesale + ${d.material.upcharge_pct.toFixed(0)}%</td><td>$${(d.material.wholesale_cost + d.material.upcharge_amount).toFixed(2)}</td></tr>
    <tr><td>Machine (bed price)</td><td>$${vc.machine_cost.toFixed(2)}</td></tr>
    <tr class="sub"><td>Pieces per sheet</td><td>${vc.pieces_per_sheet}</td></tr>
    <tr class="sub"><td>Sheets needed</td><td>${vc.sheets_needed}</td></tr>
    <tr class="sub"><td>Utilization</td><td>${vc.utilization}%</td></tr>
    <tr class="total"><td>Vendor Unit Cost</td><td>$${vc.unit_cost.toFixed(2)}</td></tr>
  `;

  // Formula breakdown
  if (d.formula) {
    const f = d.formula;
    let formulaHtml = `<h2 style="margin-top:20px;cursor:pointer;" onclick="toggleFormula()">📐 Formula <span id="formulaToggle">▼</span></h2>
    <div id="formulaPanel" style="font-family:'JetBrains Mono',monospace;font-size:13px;line-height:1.8;background:#0d1117;border:1px solid #21262d;border-radius:8px;padding:16px;">`;

    // Step 1: Nesting (same for both vendors)
    const nc = f.nesting;
    const dsText = d.job.double_sided ? ' (double-sided)' : '';
    formulaHtml += `<div style="color:#8b949e;margin-bottom:4px;">── Step 1: Nesting ──</div>`;
    formulaHtml += `<div>Sheet: ${d.material.sheet_w||96}×${d.material.sheet_h||48}" &nbsp;|&nbsp; Part: ${d.job.width}×${d.job.height}"</div>`;
    formulaHtml += `<div>Utilization = ${nc.util_calc} = <span style="color:#d4af37;">${nc.utilization}%</span></div>`;
    formulaHtml += `<div>Sheets needed = ceil(${d.job.quantity} / ${nc.pieces}) = <span style="color:#d4af37;">${nc.sheets_needed}</span></div>`;

    if (isZak) {
      // Zak's pricing model — direct pricing, no margin chain
      const zp = f.zak_pricing;
      formulaHtml += `<div style="color:#8b949e;margin-top:14px;margin-bottom:4px;">── Step 2: Zak's Pricing ──</div>`;

      // Substrate
      const sub = zp.substrate;
      formulaHtml += `<div>Substrate: $${sub.wholesale.toFixed(2)} ${sub.markup} = $${sub.marked_up.toFixed(2)} / ${nc.pieces} = <span style="color:#d4af37;">$${sub.per_unit.toFixed(2)}/unit</span></div>`;

      // Labor
      const lab = zp.labor;
      formulaHtml += `<div>Labor: ${lab.hours}h × $${lab.rate.toFixed(2)}/hr = <span style="color:#d4af37;">$${lab.total.toFixed(2)}</span></div>`;
      if (lab.tasks && lab.tasks.length) {
        formulaHtml += `<div style="font-size:11px;color:#6b7280;padding-left:16px;">${lab.tasks.map(t => `${t.task}: <span style="color:#d1d5db;">${t.hours}h</span>`).join(' | ')}</div>`;
      }

      // Consumables (if any)
      const cons = zp.consumables;
      if (cons) {
        formulaHtml += `<div>Vinyl: ${cons.billed_sqft}sqft × $${cons.sqft_cost.toFixed(2)} cost → ${cons.margin_target}% margin = <span style="color:#d4af37;">$${cons.raw_material_cost.toFixed(2)}</span></div>`;
      }

      formulaHtml += `<div style="border-top:1px solid #30363d;margin:6px 0;"></div>`;
      formulaHtml += `<div><span style="color:#22c55e;font-weight:700;">Zak's Total Per Unit: $${zp.zak_total_per_unit.toFixed(2)}</span></div>`;
      formulaHtml += `<div>Total for ${d.job.quantity}: <span style="color:#d4af37;">$${d.retail.total.toFixed(2)}</span></div>`;
      formulaHtml += `<div style="font-size:11px;color:#6b7280;margin-top:4px;">This is Zak's direct price — no broker margin added.</div>`;

    } else {
      // Jayson's pricing model
      const vc = f.vendor_cost;
      formulaHtml += `<div style="color:#8b949e;margin-top:14px;margin-bottom:4px;">── Step 2: Vendor Cost (per sheet) ──</div>`;
      formulaHtml += `<div>Material: $${vc.wholesale.toFixed(2)}</div>`;
      formulaHtml += `<div>Upcharge: ${vc.upcharge_calc} = $${vc.upcharge_amount.toFixed(2)}</div>`;
      formulaHtml += `<div>Bed price: ${vc.bed_label} = $${vc.bed_price.toFixed(2)}</div>`;
      if (vc.double_sided_add) {
        formulaHtml += `<div>Second side (50%): ${vc.double_sided_add}</div>`;
      }
      formulaHtml += `<div style="border-top:1px solid #30363d;margin:4px 0;">Total/sheet: ${vc.total_calc} = <span style="color:#d4af37;">$${vc.total_per_sheet.toFixed(2)}</span></div>`;
      formulaHtml += `<div>Unit cost: ${vc.unit_calc} = <span style="color:#d4af37;">$${vc.unit_cost.toFixed(2)}</span></div>`;

      // Step 3: Margin chain
      const mc = f.margin;
      formulaHtml += `<div style="color:#8b949e;margin-top:14px;margin-bottom:4px;">── Step 3: Margin Chain ──</div>`;
      formulaHtml += `<div>Target margin: ${mc.target_margin}% (${mc.tier})</div>`;
      formulaHtml += `<div>Base retail: ${mc.base_calc} = $${mc.base_retail.toFixed(2)}</div>`;
      if (mc.rush_mult > 0) {
        formulaHtml += `<div>Rush (+${mc.rush_mult*100}%): $${mc.base_retail.toFixed(2)} × ${(1+mc.rush_mult).toFixed(2)} = $${(mc.base_retail * (1+mc.rush_mult)).toFixed(2)}</div>`;
      }
      if (mc.volume_discount > 0) {
        formulaHtml += `<div>Volume discount (-${mc.volume_discount}%): × ${(1-mc.volume_discount/100).toFixed(2)}</div>`;
      }
      if (mc.nyc_mult > 1) {
        formulaHtml += `<div>NYC multiplier: × ${mc.nyc_mult}</div>`;
      }
      formulaHtml += `<div style="border-top:1px solid #30363d;margin:4px 0;">Final unit: <span style="color:#22c55e;font-weight:700;">$${d.retail.unit_price.toFixed(2)}</span></div>`;

      // Step 4: Your money
      formulaHtml += `<div style="color:#8b949e;margin-top:14px;margin-bottom:4px;">── Step 4: Your Cut ──</div>`;
      formulaHtml += `<div>Total sell: ${d.job.quantity} × $${d.retail.unit_price.toFixed(2)} = <span style="color:#d4af37;">$${d.retail.total.toFixed(2)}</span></div>`;
      formulaHtml += `<div>Vendor cost: ${d.job.quantity} × $${vc.unit_cost.toFixed(2)} = -$${(vc.unit_cost * d.job.quantity).toFixed(2)}</div>`;
      formulaHtml += `<div style="border-top:1px solid #30363d;margin:4px 0;"><span style="color:#22c55e;font-weight:700;">Broker fee: $${d.retail.broker_fee.toFixed(2)}</span></div>`;
      formulaHtml += `<div>Actual margin: ${d.retail.margin_pct.toFixed(1)}% (target was ${mc.target_margin}%)</div>`;
    }

    formulaHtml += `</div>`;
    document.getElementById('costTable').insertAdjacentHTML('afterend', formulaHtml);
  }

  // Sell price
  let surchargeRows = '';
  if (!isZak) {
    if (d.surcharges.contour_cut > 0) {
      surchargeRows += `<tr><td>Contour cut</td><td>$${d.surcharges.contour_cut.toFixed(2)}</td></tr>`;
    }
    if (d.surcharges.rush_premium > 0) {
      surchargeRows += `<tr><td>Rush premium</td><td>+${d.surcharges.rush_premium.toFixed(0)}%</td></tr>`;
    }
  }
  const dsLabel = d.job.double_sided ? ' (double-sided)' : '';

  document.getElementById('sellTable').innerHTML = isZak ? `
    <tr class="total"><td>Zak's Price (per unit)</td><td>$${d.retail.unit_price.toFixed(2)}</td></tr>
    <tr class="total"><td>Total — Zak Charges You</td><td>$${d.retail.total.toFixed(2)}</td></tr>
  ` : `
    ${surchargeRows ? surchargeRows : ''}
    <tr><td>Vendor unit${dsLabel}</td><td>$${vc.unit_cost.toFixed(2)}</td></tr>
    <tr class="total"><td>Your Unit Price</td><td>$${d.retail.unit_price.toFixed(2)}</td></tr>
    <tr class="total"><td>You Charge</td><td>$${d.retail.total.toFixed(2)}</td></tr>
  `;

  // Benchmarks
  const bm = d.benchmarks;
  if (bm && Object.keys(bm).length > 0) {
    let html = '<h2 style="margin-top:20px;">Competitive Benchmarks</h2>';
    html += '<div>';
    for (const [name, price] of Object.entries(bm)) {
      const yours = price >= d.retail.unit_price ? ' ✓' : '';
      html += `<div class="benchmark"><span class="name">${name}</span><span class="price">$${price.toFixed(2)}</span></div>`;
    }
    html += '</div>';
    document.getElementById('benchmarks').innerHTML = html;
  } else {
    document.getElementById('benchmarks').innerHTML = '';
  }

  // Scroll to result
  document.getElementById('result').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function toggleFormula() {
  const panel = document.getElementById('formulaPanel');
  const toggle = document.getElementById('formulaToggle');
  if (panel.style.display === 'none') {
    panel.style.display = 'block';
    toggle.textContent = '▼';
  } else {
    panel.style.display = 'none';
    toggle.textContent = '▶';
  }
}

// ── Scrapbox ──
async function saveScrap() {
  const text = document.getElementById('scrapText').value.trim();
  if (!text) return;
  const btn = document.getElementById('scrapBtn');
  btn.disabled = true; btn.textContent = 'Saving...';
  try {
    const r = await fetch('/quote/api/scrapbox', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text})
    });
    const d = await r.json();
    document.getElementById('scrapStatus').textContent = '✓ Saved ' + d.id;
    document.getElementById('scrapText').value = '';
    loadScraps();
  } catch(e) {
    document.getElementById('scrapStatus').textContent = '⚠ ' + e.message;
  }
  btn.disabled = false; btn.textContent = 'Save Note';
}

async function loadScraps() {
  try {
    const r = await fetch('/quote/api/scrapbox');
    const d = await r.json();
    const list = document.getElementById('scrapList');
    if (!d.entries || d.entries.length === 0) {
      list.innerHTML = '<div style="font-size:10px;color:#484f58;padding:8px;">No notes yet.</div>';
      return;
    }
    list.innerHTML = d.entries.map(e => `
      <div style="padding:8px 10px;border-bottom:1px solid #21262d;font-size:11px;display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
        <div style="flex:1;">
          <div style="color:#c9d1d9;white-space:pre-wrap;">${esc(e.text)}</div>
          <div style="font-size:9px;color:#484f58;margin-top:4px;">${formatTime(e.created)}</div>
        </div>
        <button class="scrap-x-btn" onclick="deleteScrap('${e.id}')" title="Delete">×</button>
        <button class="scrap-ping-btn" data-scrap-id="${e.id}" data-scrap-text="${esc(e.text)}" onclick="sendToSibylle(this)" title="Send to Sibylle">📩</button>
      </div>
    `).join('');
  } catch(e) {
    document.getElementById('scrapList').innerHTML = '<div style="font-size:10px;color:#f85149;padding:8px;">⚠ Failed to load</div>';
  }
}

async function deleteScrap(id) {
  try {
    await fetch('/quote/api/scrapbox/' + id, { method: 'DELETE' });
    loadScraps();
  } catch(e) {
    document.getElementById('scrapStatus').textContent = '⚠ Delete failed: ' + e.message;
  }
}

async function sendToSibylle(btn) {
  const text = btn.dataset.scrapText;
  const id = btn.dataset.scrapId;
  try {
    const r = await fetch('/quote/api/scrapbox/ping', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text, id})
    });
    const d = await r.json();
    document.getElementById('scrapStatus').textContent = '📩 Sent to Sibylle — ' + d.note;
  } catch(e) {
    document.getElementById('scrapStatus').textContent = '⚠ ' + e.message;
  }
}

function esc(s) { if (!s) return ''; const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
function formatTime(ts) { if (!ts) return ''; return new Date(ts).toLocaleString('en-US', {month:'short', day:'numeric', hour:'2-digit', minute:'2-digit'}); }

loadMaterials('jayson');
</script>

<!-- ── SCRAPBOX ── -->
<div class="card" style="margin-top:20px;">
  <h2>📝 Scrapbox — Notes for Sibylle</h2>
  <p style="font-size:11px;color:#6b7280;margin-bottom:12px;">Drop pricing notes, vendor intel, material costs, or anything you want me to process. I'll pick it up next session.</p>
  <textarea id="scrapText" style="width:100%;min-height:80px;padding:10px 12px;background:#0d1117;color:#d1d5db;border:1px solid #30363d;border-radius:6px;font-family:'JetBrains Mono',monospace;font-size:11px;resize:vertical;" placeholder="Jayson said acrylic sheet went up to $180..."></textarea>
  <div style="display:flex;gap:8px;margin-top:8px;align-items:center;">
    <button class="btn" onclick="saveScrap()" id="scrapBtn">Save Note</button>
    <span id="scrapStatus" style="font-size:10px;color:#6b7280;"></span>
    <button style="margin-left:auto;background:none;border:none;color:#484f58;cursor:pointer;font-size:10px;font-family:'JetBrains Mono',monospace;" onclick="loadScraps()">↻ refresh</button>
  </div>
  <div id="scrapList" style="margin-top:12px;"></div>
</div>

</body>
</html>
"""

SCRAPBOX_FILE = ROOT / "scrapbox.json"

@app.post("/api/scrapbox")
async def scrapbox_save(request: Request):
    body = await request.json()
    text = body.get("text", "").strip()
    if not text:
        return JSONResponse({"error": "empty"}, status_code=400)
    entries = []
    if SCRAPBOX_FILE.exists():
        entries = json.loads(SCRAPBOX_FILE.read_text())
    entry = {"id": f"scrap_{len(entries)+1}", "text": text, "created": datetime.now(timezone.utc).isoformat()}
    entries.append(entry)
    SCRAPBOX_FILE.write_text(json.dumps(entries, indent=2))
    return JSONResponse(entry)

@app.get("/api/scrapbox")
async def scrapbox_list():
    if not SCRAPBOX_FILE.exists():
        return JSONResponse({"entries": []})
    entries = json.loads(SCRAPBOX_FILE.read_text())
    return JSONResponse({"entries": entries[-20:]})

@app.delete("/api/scrapbox/{entry_id}")
async def scrapbox_delete(entry_id: str):
    if not SCRAPBOX_FILE.exists():
        return JSONResponse({"error": "not found"}, status_code=404)
    entries = json.loads(SCRAPBOX_FILE.read_text())
    entries = [e for e in entries if e.get("id") != entry_id]
    SCRAPBOX_FILE.write_text(json.dumps(entries, indent=2))
    return JSONResponse({"deleted": entry_id})

PING_FILE = ROOT / "pings_for_sibylle.json"

@app.post("/api/scrapbox/ping")
async def scrapbox_ping(request: Request):
    body = await request.json()
    text = body.get("text", "")
    entry_id = body.get("id", "")
    ts = datetime.now(timezone.utc).isoformat()

    pings = []
    if PING_FILE.exists():
        pings = json.loads(PING_FILE.read_text())
    pings.append({"id": entry_id, "text": text, "pinged_at": ts})
    PING_FILE.write_text(json.dumps(pings, indent=2))

    return JSONResponse({"status": "ok", "note": f"#{len(pings)} waiting"})

@app.get("/", response_class=HTMLResponse)
async def index():
    return FRONTEND


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 10281
    print(f"Print Broker Web UI: http://localhost:{port}")
    uvicorn.run(app, host="127.0.0.1", port=port)
