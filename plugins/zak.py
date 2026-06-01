"""
Zak — vendor plugin.

Fully independent from Jayson. Uses own material DB, own pricing:
- Shop rate: $88.50/hr (alt $80.50)
- Substrates: cost × 100% markup
- Vinyl/print: $1.05/sqft material cost with margin target
- Labor: task-based hours × shop rate
- Art charge: flat rate optional add-on
"""

import json
from pathlib import Path
from typing import Optional

from engine.types import MaterialSpec, MaterialTier, VendorMode

VENDOR_NAME = "Zak"
MATERIAL_DB_PATH = Path(__file__).parent.parent / "pricing_data" / "zak_material_costs.json"


def get_material_tier(name: str) -> MaterialTier:
    """Classify a material name into a tier."""
    nl = name.lower()
    commodity = ["foam core", "foam", "pvc", "sintra", "coroplast", "coro", "vinyl", "styrene"]
    premium = ["acrylic", "plexiglass", "polycarbonate", "lexan"]
    for kw in commodity:
        if kw in nl:
            return MaterialTier.COMMODITY
    for kw in premium:
        if kw in nl:
            return MaterialTier.PREMIUM
    return MaterialTier.MID_RANGE


class ZakPlugin:
    """Vendor plugin for Zak."""

    vendor_name = VENDOR_NAME
    vendor_mode = VendorMode.ZAK

    def __init__(self):
        self._materials: list[MaterialSpec] = []
        self._config: dict = {}
        self._load_data()

    def _load_data(self):
        """Load materials and config from Zak's database."""
        with open(MATERIAL_DB_PATH) as f:
            data = json.load(f)

        self._config = {
            "shop_rate": data.get("labor", {}).get("shop_rate", 88.50),
            "shop_rate_alt": data.get("labor", {}).get("shop_rate_alt", 80.50),
            "labor_tasks": data.get("labor", {}).get("tasks", []),
            "art_charge": data.get("labor", {}).get("art_charge_flat"),
        }

        # Load rigid sheets as MaterialSpecs
        for mat in data.get("rigid_sheets", []):
            if mat.get("wholesale_cost") is not None:
                name = mat["name"]
                self._materials.append(MaterialSpec(
                    name=name,
                    thickness=mat.get("thickness"),
                    wholesale_cost_per_sheet=mat["wholesale_cost"],
                    vendor_name=VENDOR_NAME,
                    tier=get_material_tier(name),
                    source="zak_db",
                    sheet_size=(96.0, 48.0),
                ))

        # Store roll stock / vinyl config for consumable pricing
        self._roll_stock = data.get("roll_stock", [])
        # Also create virtual material entries for roll stock
        for roll in self._roll_stock:
            name = roll["name"]
            self._materials.append(MaterialSpec(
                name=name,
                thickness=None,
                wholesale_cost_per_sheet=roll.get("sqft_cost", 0),
                vendor_name=VENDOR_NAME,
                tier=MaterialTier.COMMODITY,
                source="zak_db_roll",
                sheet_size=(0, 0),  # not sheet-based
            ))

    def resolve_material(self, name: str, thickness: str | None = None) -> MaterialSpec | None:
        """Look up a material and return its spec."""
        nl = name.lower()
        for mat in self._materials:
            full = f"{mat.name} {mat.thickness or ''}".strip().lower()
            if nl in full or full in nl:
                if thickness and mat.thickness:
                    if thickness.lower() not in mat.thickness.lower():
                        continue
                return mat
        return None

    def get_shop_rate(self, use_alt: bool = False) -> float:
        return self._config["shop_rate_alt"] if use_alt else self._config["shop_rate"]

    def get_standard_labor_hours(self, needs_cut: bool = False) -> float:
        """Sum standard labor tasks. Cut is conditional."""
        total = 0.0
        for task in self._config["labor_tasks"]:
            if task.get("conditional") and not needs_cut:
                continue
            total += task["hours"]
        return total

    def compute_labor_cost(self, needs_cut: bool = False, use_alt_rate: bool = False) -> float:
        hours = self.get_standard_labor_hours(needs_cut)
        rate = self.get_shop_rate(use_alt_rate)
        return round(hours * rate, 2)

    def get_bed_price(self, material: MaterialSpec, width: float, height: float,
                      quantity: int) -> float | None:
        """Zak doesn't use bed pricing — returns None to use labor-based model."""
        return None

    def get_material_upcharge_pct(self) -> float:
        """Zak uses 100% markup on substrates (cost × 2)."""
        return 1.00

    def list_materials(self) -> list[MaterialSpec]:
        return self._materials

    def get_vinyl_config(self) -> dict | None:
        """Return vinyl/print consumable pricing config, if any."""
        for roll in self._roll_stock:
            if "vinyl" in roll["name"].lower():
                return roll
        return None
