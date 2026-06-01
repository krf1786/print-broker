"""
Square Signs — competitor pricing vendor plugin.

Reverse-engineered from squaresigns.com JSON-LD and API data.
Formula: Price = Base + Rate × Area(sq ft)
No volume discounts, no tier breaks — strictly linear.

Use this plugin to benchmark competitor pricing from within
the quoting engine. Compare your quote vs what Square Signs
would charge for the same job.

Source: squaresigns.com product data (accessed May 20, 2026)
"""

from typing import Optional
from engine.types import MaterialSpec, MaterialTier, VendorMode

VENDOR_NAME = "Square Signs"

# Product parameters (base = setup fee, rate = per sqft cost)
MATERIAL_PARAMS: dict[str, dict[str, float]] = {
    "vinyl_banner_1sided":  {"base": 11.58,  "rate": 2.473,  "name": "Vinyl Banner (1-sided)"},
    "vinyl_banner_2sided":  {"base": 22.91,  "rate": 4.875,  "name": "Vinyl Banner (2-sided)"},
    "foam_board":           {"base": 10.01,  "rate": 5.004,  "name": "Foam Board"},
    "dibond":               {"base": 12.99,  "rate": 10.615, "name": "Dibond (White Aluminum)"},
    "coroplast":            {"base": 3.91,   "rate": 4.822,  "name": "Coroplast"},
    "matte_photo_paper":    {"base": 0.00,   "rate": 3.668,  "name": "Matte Photo Paper"},
    "gloss_photo_poster":   {"base": 0.00,   "rate": 5.638,  "name": "Gloss Photo Poster"},
    "adhesive_foam_board":  {"base": 0.00,   "rate": 7.778,  "name": "Adhesive Foam Board"},
    "pvc":                  {"base": 0.00,   "rate": 8.765,  "name": "PVC"},
    "styrene":              {"base": 0.00,   "rate": 9.240,  "name": "Styrene"},
}

# Product names by material — for resolve_material matching
PRODUCT_NAMES: dict[str, str] = {
    "banner": "vinyl_banner_1sided",
    "double sided banner": "vinyl_banner_2sided",
    "2 sided banner": "vinyl_banner_2sided",
    "foam board": "foam_board",
    "foamcore": "foam_board",
    "foam core": "foam_board",
    "dibond": "dibond",
    "aluminum": "dibond",
    "aluminum composite": "dibond",
    "coroplast": "coroplast",
    "coro": "coroplast",
    "corrugated plastic": "coroplast",
    "matte photo paper": "matte_photo_paper",
    "photo paper": "matte_photo_paper",
    "gloss photo": "gloss_photo_poster",
    "gloss poster": "gloss_photo_poster",
    "adhesive foam": "adhesive_foam_board",
    "adhesive foam board": "adhesive_foam_board",
    "pvc": "pvc",
    "sintra": "pvc",
    "styrene": "styrene",
}


def calculate(width: float, height: float, material: str,
              qty: int = 1, double_sided: bool = False) -> dict:
    """
    Calculate Square Signs price for a product.

    Args:
        width: Width in inches
        height: Height in inches
        material: Material key (e.g. 'vinyl_banner_1sided', 'foam_board')
        qty: Quantity (default 1)
        double_sided: If True, uses 2-sided banner pricing

    Returns:
        dict with unit_price, total_price, sqft, and formula breakdown
    """
    # Resolve material to correct key
    if double_sided and material == "vinyl_banner_1sided":
        material = "vinyl_banner_2sided"

    params = MATERIAL_PARAMS.get(material)
    if not params:
        return {"error": f"Unknown material: {material}"}

    sqft = (width * height) / 144.0
    unit_price = params["base"] + params["rate"] * sqft
    total_price = unit_price * qty

    return {
        "material": params["name"],
        "width_in": width,
        "height_in": height,
        "sqft": round(sqft, 2),
        "base": params["base"],
        "rate": params["rate"],
        "unit_price": round(unit_price, 2),
        "qty": qty,
        "total_price": round(total_price, 2),
        "formula": f"${params['base']:.2f} + {sqft:.1f}×${params['rate']:.3f} = ${unit_price:.2f}/ea",
    }


class SquareSignsPlugin:
    """Vendor plugin for Square Signs (competitive benchmark)."""

    vendor_name = VENDOR_NAME
    vendor_mode = VendorMode.MARKET  # It's a competitor, not a vendor we use

    def __init__(self):
        self._materials = self._build_materials()

    @staticmethod
    def _build_materials() -> list[MaterialSpec]:
        """Build material list from Square Signs parameters."""
        materials = []
        for key, params in MATERIAL_PARAMS.items():
            tier = MaterialTier.COMMODITY
            if "dibond" in key:
                tier = MaterialTier.MID_RANGE
            materials.append(MaterialSpec(
                name=params["name"],
                thickness=None,
                wholesale_cost_per_sheet=params["base"],  # Not exactly a sheet cost, but the fixed component
                vendor_name=VENDOR_NAME,
                tier=tier,
                source="squaresigns_scrape",
            ))
        return materials

    def resolve_material(self, name: str, thickness: str | None = None) -> MaterialSpec | None:
        """Match a material name to Square Signs specs."""
        nl = name.lower()
        for keyphrase, key in PRODUCT_NAMES.items():
            if keyphrase in nl:
                params = MATERIAL_PARAMS[key]
                return MaterialSpec(
                    name=params["name"],
                    thickness=thickness,
                    wholesale_cost_per_sheet=params["base"],
                    vendor_name=VENDOR_NAME,
                    tier=MaterialTier.COMMODITY if "dibond" not in key else MaterialTier.MID_RANGE,
                    source="squaresigns_scrape",
                )
        return None

    def get_bed_price(self, material: MaterialSpec, width: float, height: float,
                      quantity: int) -> float | None:
        """Square Signs doesn't use bed pricing — returns None to use default."""
        return None

    def get_material_upcharge_pct(self) -> float:
        """Not applicable — Square Signs has its own pricing model."""
        return 0.0

    def list_materials(self) -> list[MaterialSpec]:
        return self._materials

    def compare_with_vendor(self, width: float, height: float, material: str,
                            qty: int, vendor_price: float, double_sided: bool = False) -> dict:
        """
        Compare a vendor's price against Square Signs.
        Useful for competitive analysis when quoting.

        Args:
            width, height: Size in inches
            material: Material key
            qty: Quantity
            vendor_price: Your/handler's unit price
            double_sided: Whether banner is double-sided

        Returns:
            dict with both prices, difference, and recommendation
        """
        ss = calculate(width, height, material, qty, double_sided)
        if "error" in ss:
            return ss

        diff = vendor_price - ss["unit_price"]
        pct = (diff / ss["unit_price"]) * 100

        return {
            "square_signs_price": ss["unit_price"],
            "your_price": round(vendor_price, 2),
            "difference": round(diff, 2),
            "difference_pct": round(pct, 1),
            "competitive": diff <= 0,
            "advice": (
                f"You're {abs(pct):.0f}% {'above' if diff > 0 else 'below'} "
                f"Square Signs' price of ${ss['unit_price']:.2f}. "
                f"{'You can raise your price.' if diff < 0 else 'They are underpricing you — consider your value add.' if diff > 0 else 'Price matched.'}"
            ),
            "sqft": ss["sqft"],
        }
