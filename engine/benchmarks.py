"""
Competitive benchmark data loader and comparison utilities.

Loads market_benchmarks.json and provides comparison functions.
"""

import json
from pathlib import Path
from typing import Any

from engine.types import MaterialSpec

_DEFAULT_BENCHMARKS_PATH = Path(__file__).parent.parent / "pricing_data" / "market_benchmarks.json"


def load_benchmarks(path: Path | None = None) -> dict[str, Any]:
    """Load competitive benchmark data from JSON file."""
    p = path or _DEFAULT_BENCHMARKS_PATH
    if not p.exists():
        return {"competitors": {}}
    with open(p) as f:
        return json.load(f)


def get_benchmark_price(
    material: MaterialSpec,
    width: float,
    height: float,
    benchmarks: dict[str, Any] | None = None,
) -> dict[str, float]:
    """Get competitive prices for a given material and size."""
    if benchmarks is None:
        benchmarks = load_benchmarks()

    result: dict[str, float] = {}
    comps = benchmarks.get("competitors", {})
    for name, data in comps.items():
        for product in data.get("products", []):
            product_mat = product.get("material", "")
            product_w = product.get("width", 0)
            product_h = product.get("height", 0)
            # Fuzzy match: material name substring, size within 2"
            mat_name_lower = material.name.lower()
            if (product_mat.lower() in mat_name_lower or mat_name_lower in product_mat.lower()):
                if abs(product_w - width) < 2 and abs(product_h - height) < 2:
                    result[name] = product.get("price", 0)
                    break
    return result
