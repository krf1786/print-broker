"""
Print Broker Pricing Engine v2 — Vendor-Independent Pricing Engine.

Architecture C+: BHR Costing + MaxRects BSSF Nesting + Vendor Plugins +
Modular Surcharge Stack + Tiered Margin Engine + Competitive Benchmarks.
"""

from engine.types import (
    Rect, Placement, NestingResult,
    MaterialSpec, BHRProfile, SheetCost, VendorCost,
    SurchargeResult, QuoteResult,
    MaterialTier, RushTier, FinishType, VendorMode, OutputFormat,
)
from engine.costing import compute_sheet_cost, compute_vendor_cost
from engine.nesting import maxrects_bssf, grid_nesting_fastpath
from engine.surcharges import compute_surcharges
from engine.margin import apply_margin, competitive_check
from engine.vendors import load_plugins, resolve_material
from engine.output import format_terminal, format_email_html, format_json, format_benchmark_comparison

__all__ = [
    # Types
    "Rect", "Placement", "NestingResult",
    "MaterialSpec", "BHRProfile", "SheetCost", "VendorCost",
    "SurchargeResult", "QuoteResult",
    "MaterialTier", "RushTier", "FinishType", "VendorMode", "OutputFormat",
    # Core engine
    "compute_sheet_cost", "compute_vendor_cost",
    "maxrects_bssf", "grid_nesting_fastpath",
    "compute_surcharges",
    "apply_margin", "competitive_check",
    # Vendors
    "load_plugins", "resolve_material",
    # Output
    "format_terminal", "format_email_html", "format_json", "format_benchmark_comparison",
]
