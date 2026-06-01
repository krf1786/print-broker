"""
Margin Engine — tiered broker margin application + competitive checks.

Formula:
  base_retail = (vendor_unit_cost + surcharge_per_unit) / (1 - margin_pct)
  with_rush = base_retail x (1 + rush_multiplier)
  with_volume = with_rush x (1 - volume_discount_pct)
  with_nyc = with_volume x nyc_multiplier
  final = max(minimum_job_fee, with_nyc x quantity) / quantity

Returns: (retail_unit, retail_total, broker_fee, actual_margin_pct)
"""

import json
from pathlib import Path
from typing import Any

from engine.types import MaterialTier, SurchargeResult

_DEFAULT_CONFIG_PATH = Path(__file__).parent.parent / "config" / "defaults.json"


def _load_config(config: dict[str, Any] | None = None) -> dict[str, Any]:
    if config is not None:
        return config
    with open(_DEFAULT_CONFIG_PATH) as f:
        return json.load(f)


def apply_margin(
    vendor_unit_cost: float,
    quantity: int,
    material_tier: MaterialTier,
    surcharges: SurchargeResult,
    config: dict[str, Any] | None = None,
    override_margin_pct: float | None = None,
) -> tuple[float, float, float, float]:
    """
    Apply broker margin to produce retail pricing.

    Formula:
      base_retail = (vendor_unit_cost + surcharge_per_unit) / (1 - margin_pct)
      with_rush = base_retail x (1 + rush_multiplier)
      with_volume = with_rush x (1 - volume_discount_pct)
      with_nyc = with_volume x nyc_multiplier
      final = max(minimum_job_fee, with_nyc x quantity) / quantity

    Returns: (retail_unit, retail_total, broker_fee, actual_margin_pct)
    """
    cfg = _load_config(config)
    margins = cfg["margins"]
    min_fee = cfg["surcharges"]["minimum_job_fee"]

    tier_key = material_tier.value if isinstance(material_tier, MaterialTier) else material_tier
    margin_pct = override_margin_pct if override_margin_pct is not None else margins[tier_key]

    # Apply margin
    surcharge_per_unit = surcharges.total_surcharge_per_unit
    denom = 1.0 - margin_pct
    base_retail_unit = (vendor_unit_cost + surcharge_per_unit) / denom if denom > 0 else vendor_unit_cost

    # Rush
    with_rush = base_retail_unit * (1.0 + surcharges.rush_multiplier)

    # Volume discount
    with_volume = with_rush * (1.0 - surcharges.volume_discount_pct)

    # NYC multiplier
    with_nyc_unit = with_volume * surcharges.nyc_multiplier

    # Minimum job fee enforcement
    with_nyc_total = with_nyc_unit * quantity
    if with_nyc_total < min_fee:
        surcharges.minimum_fee_applied = True
        with_nyc_unit = min_fee / quantity
        with_nyc_total = min_fee

    # Final
    retail_unit = round(with_nyc_unit, 2)
    retail_total = round(retail_unit * quantity, 2)
    broker_fee = round(
        retail_total
        - (vendor_unit_cost * quantity)
        - (surcharge_per_unit * quantity),
        2,
    )
    total_costs = (vendor_unit_cost * quantity) + (surcharge_per_unit * quantity)
    actual_margin = (
        round((retail_total - total_costs) / retail_total * 100, 1)
        if retail_total > 0
        else 0.0
    )

    return retail_unit, retail_total, broker_fee, actual_margin


def competitive_check(
    retail_unit: float,
    material_name: str,
    width: float,
    height: float,
    benchmarks: dict[str, Any],
) -> tuple[list[str], dict[str, float]]:
    """
    Compare computed price against competitive benchmarks.

    Returns:
    - warnings: list of warning strings (empty if price is competitive)
    - comparison: dict of competitor -> price
    """
    warnings: list[str] = []
    comparison: dict[str, float] = {}

    comps = benchmarks.get("competitors", {})
    for name, data in comps.items():
        # Find matching product
        for product in data.get("products", []):
            product_mat = product.get("material", "")
            product_w = product.get("width", 0)
            product_h = product.get("height", 0)
            if (product_mat.lower() in material_name.lower()
                and abs(product_w - width) < 2
                and abs(product_h - height) < 2):
                comp_price = product["price"]
                comparison[name] = comp_price
                # Flag if we're >20% above
                if retail_unit > comp_price * 1.20:
                    warnings.append(
                        f"WARNING: Your price (${retail_unit:.2f}) is >20% above "
                        f"{name} (${comp_price:.2f}). Consider adjusting margin."
                    )
                break

    return warnings, comparison
