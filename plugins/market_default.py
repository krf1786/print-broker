"""
Industry benchmark default — vendor plugin.

Uses industry-average material costs from deep research benchmarks.
Falls back to BHR costing for bed price.
"""

from typing import Optional

from engine.types import MaterialSpec, MaterialTier, VendorMode

# Import tier classifier from jayson_artistic (shared utility)
from plugins.jayson_artistic import get_material_tier


class MarketDefaultPlugin:
    """Vendor plugin using industry benchmark material costs."""

    vendor_name = "Industry Benchmark (Market Default)"
    vendor_mode = VendorMode.MARKET

    # Industry benchmark material costs (research §5.3, Appendix)
    DEFAULT_MATERIALS: dict[tuple[str, str], float] = {
        ("foam core", "3/16\""): 12.00,
        ("foam core", "1/2\""): 18.00,
        ("sintra", "3mm"): 25.00,
        ("sintra", "6mm"): 38.00,
        ("acrylic", "1/8\""): 50.00,
        ("acrylic", "1/4\""): 75.00,
        ("dibond", "3mm"): 45.00,
        ("styrene", "1/16\""): 30.00,
        ("styrene", "1/8\""): 45.00,
        ("coroplast", "4mm"): 10.00,
        ("ultraboard", "3/16\""): 50.00,
        ("ultraboard", "1/2\""): 90.00,
        ("vinyl", "3mil"): 18.00,
    }

    # Sheet sizes — roll-stock materials use 60×120, sheet goods use 96×48
    _ROLL_STOCK = {"foam core", "coroplast", "vinyl"}
    _SHEET_GOODS = {"sintra", "acrylic", "dibond", "styrene", "ultraboard"}

    def __init__(self):
        pass

    def resolve_material(self, name: str, thickness: str | None = None) -> MaterialSpec | None:
        """Look up a material and return its spec. Returns None if not found."""
        nl = name.lower()
        for (mat_name, mat_thick), cost in self.DEFAULT_MATERIALS.items():
            if mat_name in nl:
                if thickness and mat_thick and thickness.lower() not in mat_thick.lower():
                    continue
                tier = get_material_tier(mat_name)
                sz = (60.0, 120.0) if mat_name in self._ROLL_STOCK else (96.0, 48.0)
                return MaterialSpec(
                    name=mat_name.title(),
                    thickness=mat_thick,
                    wholesale_cost_per_sheet=cost,
                    vendor_name="Industry Benchmark",
                    tier=tier,
                    source="market_default",
                    sheet_size=sz,
                )
        return None

    def get_bed_price(self, material=None, width=None, height=None,
                      quantity=None) -> float | None:
        """Always use BHR engine, never override."""
        return None

    def get_material_upcharge_pct(self) -> float:
        """Return industry standard upcharge."""
        return 0.30

    def list_materials(self) -> list[MaterialSpec]:
        """Return all materials available from this vendor."""
        return [
            MaterialSpec(
                name=name.title(),
                thickness=thick,
                wholesale_cost_per_sheet=cost,
                vendor_name="Industry Benchmark",
                tier=get_material_tier(name),
                source="market_default",
                sheet_size=(60.0, 120.0) if name in self._ROLL_STOCK else (96.0, 48.0),
            )
            for (name, thick), cost in self.DEFAULT_MATERIALS.items()
        ]
