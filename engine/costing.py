"""
BHR (Budgeted Hourly Rate) Cost Engine.

Computes vendor-level costs per sheet and per unit using:
- Material wholesale cost + upcharge
- Machine cost from BHR x time
- Double-sided second-pass surcharge

This replaces the opaque $200 bed price with computed costs.
"""

from typing import Callable

from engine.types import (
    MaterialSpec, BHRProfile, SheetCost, VendorCost,
    Rect, NestingResult,
)


def compute_sheet_cost(
    material: MaterialSpec,
    bhr_profile: BHRProfile,
    material_upcharge_pct: float = 0.30,
    bed_price_override: float | None = None,
) -> SheetCost:
    """
    Compute the fully-loaded vendor cost for one 96x48 sheet.

    BHR Formula (default):
      Bed Cost = BHR × (Print Time + Setup Time) / 60

    If bed_price_override is provided, use it directly instead of BHR.
    This bridges the gap between computed BHR and real-world bed pricing
    (e.g., Jayson's $200 bed price vs BHR-computed ~$12).
    """
    # Machine / bed cost
    if bed_price_override is not None:
        machine_cost = round(bed_price_override, 2)
    else:
        total_minutes = bhr_profile.print_time_per_sheet_min + bhr_profile.setup_time_per_sheet_min
        machine_cost = round(bhr_profile.bhr * total_minutes / 60.0, 2)

    # Material upcharge
    material_upcharge_amount = round(
        material.wholesale_cost_per_sheet * (1 + material_upcharge_pct), 2
    )

    total = round(material_upcharge_amount + machine_cost, 2)

    return SheetCost(
        material_cost=material.wholesale_cost_per_sheet,
        material_upcharge_pct=material_upcharge_pct,
        material_upcharge_amount=material_upcharge_amount,
        machine_cost=machine_cost,
        bed_cost=machine_cost,
        total_per_sheet=total,
    )


def compute_vendor_cost(
    material: MaterialSpec,
    width: float,
    height: float,
    quantity: int,
    double_sided: bool,
    bhr_profile: BHRProfile,
    nesting_fn: Callable[..., NestingResult],
    material_upcharge_pct: float = 0.30,
    bed_price_override: float | None = None,
    pieces_per_sheet_override: int | None = None,
) -> VendorCost:
    """
    Full vendor cost computation.

    1. Run nesting (or use override) to get pieces_per_sheet
    2. Compute sheet cost via BHR (or use bed_price_override)
    3. Double-sided adds 50% of bed_cost
    4. Divide by pieces_per_sheet for unit cost
    """
    if pieces_per_sheet_override is not None:
        pieces_per_sheet = pieces_per_sheet_override
        sheets_needed = (quantity + pieces_per_sheet - 1) // pieces_per_sheet if quantity > 0 else 1
        utilization = (pieces_per_sheet * width * height) / (96 * 48)
    else:
        sheet_w, sheet_h = material.sheet_size
        nesting_result = nesting_fn(
            rects=[Rect(width, height)],
            sheet_w=sheet_w,
            sheet_h=sheet_h,
            allow_rotation=True,
            quantity=quantity,
        )
        pieces_per_sheet = nesting_result.pieces_per_sheet
        sheets_needed = nesting_result.sheets_needed
        utilization = nesting_result.utilization

    # Sheet cost — use BHR or bed_price_override
    sheet_cost = compute_sheet_cost(
        material, bhr_profile, material_upcharge_pct,
        bed_price_override=bed_price_override,
    )

    # Double-sided second pass
    if double_sided:
        # Second side adds 50% of bed cost
        second_side_cost = round(sheet_cost.bed_cost * 0.50, 2)
        total_per_sheet = round(sheet_cost.total_per_sheet + second_side_cost, 2)
        sheet_cost.total_per_sheet = total_per_sheet
        sheet_cost.bed_cost = round(sheet_cost.bed_cost + second_side_cost, 2)

    # Unit cost
    vendor_unit = round(
        sheet_cost.total_per_sheet / pieces_per_sheet, 2
    ) if pieces_per_sheet > 0 else sheet_cost.total_per_sheet
    vendor_total = round(vendor_unit * quantity, 2)

    return VendorCost(
        sheet_cost=sheet_cost,
        pieces_per_sheet=pieces_per_sheet,
        sheets_needed=sheets_needed,
        vendor_unit_cost=vendor_unit,
        vendor_total=vendor_total,
        utilization=utilization,
    )
