"""
Surcharge Stack — modular surcharge computation.

Layer order:
1. Contour cut: max($25, $0.25/inch x linear_inches)
2. VDP setup: $75 simple / $150 complex (if vdp_records > 0)
3. Rush premium: multiplier from tier table
4. Volume discount: tiered by quantity
5. NYC multiplier: geographic premium
6. Minimum job fee: enforced in margin layer
"""

import json
from pathlib import Path
from typing import Any

from engine.types import FinishType, RushTier, SurchargeResult

_DEFAULT_CONFIG_PATH = Path(__file__).parent.parent / "config" / "defaults.json"


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load configuration from JSON file."""
    path = config_path or _DEFAULT_CONFIG_PATH
    with open(path) as f:
        return json.load(f)


def compute_surcharges(
    finish_types: list[FinishType],
    rush_tier: RushTier,
    vdp_records: int,
    contour_cut_linear_inches: float,
    quantity: int,
    config: dict[str, Any] | None = None,
) -> SurchargeResult:
    """
    Compute all surcharges for a job.

    Layer order:
    1. Contour cut: max($25, $0.25/inch x linear_inches)
    2. VDP setup: $75 simple / $150 complex
    3. Rush premium: multiplier from tier table
    4. Volume discount: tiered by quantity
    5. NYC multiplier: geographic premium
    6. Minimum job fee: enforced in margin layer
    """
    if config is None:
        config = load_config()

    sc = config["surcharges"]

    # 1. Contour cut
    contour_cost = 0.0
    if FinishType.CONTOUR_CUT in finish_types:
        rate = sc["contour_cut"]["rate_per_linear_inch"]
        contour_cost = max(
            sc["contour_cut"]["minimum"],
            rate * contour_cut_linear_inches,
        )
        contour_cost = round(contour_cost, 2)

    # 2. VDP setup
    vdp_cost = 0.0
    if vdp_records > 0:
        vdp_cost = sc["vdp"]["simple_setup"] if vdp_records <= 10 else sc["vdp"]["complex_setup"]

    # 3. Rush multiplier
    rush_tier_key = rush_tier.value if isinstance(rush_tier, RushTier) else rush_tier
    rush_mult = sc["rush_tiers"].get(rush_tier_key, 0.0)

    # 4. Volume discount
    vol_discount = 0.0
    for tier in config["volume_discounts"]["tiers"]:
        if tier["min_qty"] <= quantity <= tier["max_qty"]:
            vol_discount = tier["discount_pct"] / 100.0
            break

    # 5. NYC multiplier
    nyc_mult = sc["nyc_multiplier"]

    # Per-unit surcharge
    surcharge_per_unit = round(contour_cost / max(quantity, 1), 2)

    return SurchargeResult(
        contour_cut_cost=contour_cost,
        contour_cut_linear_inches=contour_cut_linear_inches,
        vdp_setup_cost=vdp_cost,
        rush_multiplier=rush_mult,
        rush_tier=rush_tier if isinstance(rush_tier, RushTier) else RushTier(rush_tier),
        volume_discount_pct=vol_discount,
        nyc_multiplier=nyc_mult,
        total_surcharge_per_unit=surcharge_per_unit,
    )
