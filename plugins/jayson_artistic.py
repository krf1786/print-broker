"""
Jayson @ Artistic Group — vendor plugin.

Loads material data from /root/print-broker/pricing_data/material_costs.json.
Uses Jayson's formula: material + 30% upcharge + bed_price (configurable).
Bed price defaults to None (use BHR engine) but $200 override is available.
"""

import json
from pathlib import Path
from typing import Optional

from engine.types import MaterialSpec, MaterialTier, VendorMode

VENDOR_NAME = "Jayson @ Artistic Group"
MATERIAL_DB_PATH = Path(__file__).parent.parent / "pricing_data" / "material_costs.json"

# Material tier classification — used for both Jayson and market plugins
_TIER_MATERIALS: dict[str, list[str]] = {
    "commodity": ["foam core", "foam", "pvc", "sintra", "coroplast", "coro", "vinyl", "styrene", "chipboard"],
    "mid_range": ["dibond", "banner", "ultraboard", "gatorboard", "gator", "backlit", "magnet"],
    "premium": ["acrylic", "plexiglass", "polycarbonate", "lexan"],
}


def get_material_tier(name: str) -> MaterialTier:
    """Classify a material name into a tier."""
    nl = name.lower()
    for tier, keywords in _TIER_MATERIALS.items():
        if any(kw in nl for kw in keywords):
            return MaterialTier(tier)
    return MaterialTier.MID_RANGE


class JaysonArtisticPlugin:
    """Vendor plugin for Jayson @ Artistic Group."""

    vendor_name = VENDOR_NAME
    vendor_mode = VendorMode.JAYSON

    def __init__(self, bed_price_override: float | None = None):
        self._bed_price_override = bed_price_override  # None = use BHR
        self._materials: list[MaterialSpec] = []
        self._load_materials()

    @staticmethod
    def _get_sheet_size(name: str, tier: MaterialTier) -> tuple[float, float]:
        """Determine the sheet size for a given material.
        
        Jayson's standard is 60×120 (roll-fed). Exceptions that use 96×48:
        - Dibond (comes in 4×8 sheets)
        - PVC / Sintra (typically 4×8)
        - Acrylic (from E&T, typically 4×8)
        """
        nl = name.lower()
        # Materials that come in 4×8 sheets rather than Jayson's roll stock
        exceptions_96x48 = ["dibond", "pvc", "sintra", "acrylic", "polycarbonate", "lexan"]
        if any(ex in nl for ex in exceptions_96x48):
            return (96.0, 48.0)
        return (60.0, 120.0)  # Jayson's standard roll

    def _load_materials(self):
        """Load materials from the material_costs.json database."""
        with open(MATERIAL_DB_PATH) as f:
            data = json.load(f)
        for mat in data.get("rigid_sheets", []):
            if mat.get("wholesale_cost") is not None:
                name = mat["name"]
                tier = get_material_tier(name)
                # Jayson's standard sheet is 60×120 (confirmed 2026-05-11 — 24×36 fits 6-up)
                # Some materials may use 96×48; override with sheet_size_override when needed
                sheet_sz = self._get_sheet_size(name, tier)
                self._materials.append(MaterialSpec(
                    name=name,
                    thickness=mat.get("thickness"),
                    wholesale_cost_per_sheet=mat["wholesale_cost"],
                    vendor_name="Jayson @ Artistic Group",
                    tier=tier,
                    source="jayson_db",
                    sheet_size=sheet_sz,
                ))

    def resolve_material(self, name: str, thickness: str | None = None) -> MaterialSpec | None:
        """Look up a material and return its spec. Returns None if not found."""
        nl = name.lower()
        for mat in self._materials:
            full = f"{mat.name} {mat.thickness or ''}".strip().lower()
            if nl in full or full in nl:
                if thickness and mat.thickness:
                    if thickness.lower() not in mat.thickness.lower():
                        continue
                return mat
        return None

    def get_bed_price(self, material: MaterialSpec, width: float, height: float,
                      quantity: int) -> float | None:
        """Return bed price. Uses $200 default (Fujifilm Acuity Prime bed cost).
        Override via bed_price_override in constructor for custom pricing."""
        if self._bed_price_override is not None:
            return self._bed_price_override
        return 200.0  # Default: $200 Fujifilm bed price

    def get_material_upcharge_pct(self) -> float:
        """Return vendor's material upcharge percentage."""
        return 0.30  # Jayson's standard 30%

    def list_materials(self) -> list[MaterialSpec]:
        """Return all materials available from this vendor."""
        return self._materials
