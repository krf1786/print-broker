# Deprecated: Artistic Group Spreadsheet Formula

**Status:** Historical reference only
**Replaced by:** `current-formula.md` (verbal formula from vendor, 2026-05-08)

## The Old Formula

```
Customer Price = (Material_Cost × 2 + $100)

Modifiers:
  + ComplexCut (☑):  × 1.1  (+10%)
  + <50% Sheet Usage (☑):  ÷ 2
  + Both:  × 1.1 ÷ 2
```

## Why It's Deprecated

The vendor now uses a different verbal formula (material + 30% upcharge + bed price model). The old spreadsheet formula was from a different era. Keeping it here for reference in case pricing history matters.

## Example (Old Way)

1 sheet 3/16" Foam Core ($12.40):
- Standard: ($12.40 × 2 + $100) = $124.80
- With ComplexCut: $124.80 × 1.1 = $137.28
- With <50% usage: $124.80 ÷ 2 = $62.40
