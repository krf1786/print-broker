"""
Core data types for the Print Broker Pricing Engine.

Enums, dataclasses, and type aliases used throughout the engine.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class MaterialTier(str, Enum):
    """Material classification driving margin tiers."""
    COMMODITY = "commodity"       # foam core, PVC, coroplast, vinyl, styrene
    MID_RANGE = "mid_range"       # dibond, ultraboard, gatorboard, banners
    PREMIUM = "premium"           # acrylic, polycarbonate, lexan


class RushTier(str, Enum):
    """Rush service tiers."""
    STANDARD = "standard"         # 5-7 business days
    THREE_DAY = "three_day"       # 3 business days
    TWO_DAY = "two_day"           # 2 business days
    NEXT_DAY = "next_day"         # next business day
    SAME_DAY = "same_day"         # same day (if available)


class FinishType(str, Enum):
    """Finish/specialty options."""
    NONE = "none"
    CONTOUR_CUT = "contour_cut"   # Zund digital cut
    GROMMETS = "grommets"
    HEM = "hem"
    LAMINATION = "lamination"
    MOUNTING = "mounting"


class VendorMode(str, Enum):
    """Vendor selection mode."""
    JAYSON = "jayson"             # Jayson @ Artistic Group (actual vendor data)
    ZAK = "zak"                   # Zak (independent vendor, separate DB)
    MARKET = "market"             # Industry benchmark defaults
    SQUARE_SIGNS = "square_signs" # Square Signs competitor benchmark
    AUTO = "auto"                 # Try vendors in order: Jayson → Zak → market


class OutputFormat(str, Enum):
    """Output formatting modes."""
    TERMINAL = "terminal"
    HTML = "html"
    JSON = "json"


# ── Core Dataclasses ──────────────────────────────────────────────


@dataclass
class Rect:
    """Rectangle with width/height for nesting."""
    w: float
    h: float


@dataclass
class Placement:
    """Result of placing one rectangle on a sheet."""
    x: float
    y: float
    w: float
    h: float
    rotated: bool = False


@dataclass
class NestingResult:
    """Output of the nesting engine for one sheet type."""
    placements: list[Placement]
    pieces_per_sheet: int
    utilization: float          # 0.0 to 1.0
    sheets_needed: int
    total_pieces: int


@dataclass
class MaterialSpec:
    """Resolved material specification."""
    name: str
    thickness: Optional[str]
    wholesale_cost_per_sheet: float   # $ per sheet
    vendor_name: str
    tier: MaterialTier
    source: str                 # "jayson_db" | "market_default"
    sheet_size: tuple[float, float] = (96.0, 48.0)  # (width, height) in inches — foam uses 60x120


@dataclass
class BHRProfile:
    """Budgeted Hourly Rate for a machine."""
    machine_name: str
    bhr: float                  # $/hr fully burdened
    print_time_per_sheet_min: float  # minutes per 96x48 sheet
    setup_time_per_sheet_min: float  # minutes per sheet


@dataclass
class SheetCost:
    """Vendor-level cost for one sheet."""
    material_cost: float        # wholesale material
    material_upcharge_pct: float  # e.g., 0.30
    material_upcharge_amount: float
    machine_cost: float         # BHR x (print+setup time) / 60
    bed_cost: float             # machine_cost (for backward compat naming)
    total_per_sheet: float      # material_upcharge + machine_cost


@dataclass
class VendorCost:
    """Complete vendor cost for a job."""
    sheet_cost: SheetCost
    pieces_per_sheet: int
    sheets_needed: int
    vendor_unit_cost: float     # per-piece cost from vendor
    vendor_total: float         # vendor_unit_cost x qty
    utilization: float


@dataclass
class SurchargeResult:
    """All surcharges applied to a job."""
    contour_cut_cost: float = 0.0
    contour_cut_linear_inches: float = 0.0
    vdp_setup_cost: float = 0.0
    rush_multiplier: float = 0.0
    rush_tier: RushTier = RushTier.STANDARD
    minimum_fee_applied: bool = False
    volume_discount_pct: float = 0.0
    nyc_multiplier: float = 1.15
    total_surcharge_per_unit: float = 0.0


@dataclass
class QuoteResult:
    """Complete quote output."""
    # Inputs
    material: MaterialSpec
    width: float
    height: float
    quantity: int
    double_sided: bool
    finish_types: list[FinishType]
    rush_tier: RushTier
    vdp_records: int
    vendor_mode: VendorMode
    margin_pct: float           # target margin (e.g., 0.40)

    # Computed
    vendor_cost: VendorCost
    surcharges: SurchargeResult
    retail_unit: float
    retail_total: float
    broker_fee: float
    actual_margin_pct: float
    competitive_benchmarks: dict[str, float] = field(default_factory=dict)

    # Warnings
    warnings: list[str] = field(default_factory=list)

    # Metadata
    generated_at: str = ""      # ISO timestamp
    quote_id: str = ""          # unique ID
