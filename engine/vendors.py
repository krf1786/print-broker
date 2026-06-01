"""
Vendor Plugin Registry — loads and manages vendor plugins.

Implements the plugin registry pattern where each vendor is a Python
module conforming to the VendorPlugin protocol.
"""

from typing import Protocol, runtime_checkable

from engine.types import MaterialSpec, VendorMode


@runtime_checkable
class VendorPlugin(Protocol):
    """Interface that all vendor plugins must implement."""

    @property
    def vendor_name(self) -> str: ...

    @property
    def vendor_mode(self) -> VendorMode: ...

    def resolve_material(self, name: str, thickness: str | None = None) -> MaterialSpec | None:
        """Look up a material and return its spec. Returns None if not found."""
        ...

    def get_bed_price(self, material: MaterialSpec, width: float, height: float,
                      quantity: int) -> float | None:
        """Return vendor-specific bed price override. Returns None to use BHR default."""
        ...

    def get_material_upcharge_pct(self) -> float:
        """Return vendor's material upcharge percentage (e.g., 0.30 for 30%)."""
        ...

    def list_materials(self) -> list[MaterialSpec]:
        """Return all materials available from this vendor."""
        ...


def load_plugins(bed_price_override: float | None = None) -> dict[VendorMode, VendorPlugin]:
    """Load all available vendor plugins."""
    from plugins.jayson_artistic import JaysonArtisticPlugin
    from plugins.zak import ZakPlugin
    from plugins.market_default import MarketDefaultPlugin
    from plugins.square_signs import SquareSignsPlugin

    return {
        VendorMode.JAYSON: JaysonArtisticPlugin(bed_price_override=bed_price_override),
        VendorMode.ZAK: ZakPlugin(),
        VendorMode.MARKET: MarketDefaultPlugin(),
        VendorMode.SQUARE_SIGNS: SquareSignsPlugin(),
    }


def resolve_material(
    name: str,
    thickness: str | None,
    vendor_mode: VendorMode,
    plugins: dict[VendorMode, VendorPlugin],
) -> MaterialSpec | None:
    """
    Resolve a material specification.

    Strategy:
    - JAYSON mode: try Jayson's DB first, fall back to market if not found
    - MARKET mode: use market defaults only
    - AUTO mode: try Jayson first, then market
    """
    if vendor_mode == VendorMode.AUTO:
        order = [VendorMode.JAYSON, VendorMode.MARKET]
    else:
        order = [vendor_mode]

    for mode in order:
        plugin = plugins.get(mode)
        if plugin:
            mat = plugin.resolve_material(name, thickness)
            if mat:
                return mat
    return None
