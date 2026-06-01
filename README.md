# Print Broker Pricing System

A living pricing reference for wide format print quoting. Built from actual vendor conversations and material costs — not web-scraped market averages.

## Structure

```
print-broker/
├── pricing_data/       Material costs, vendors
├── formulas/           Pricing formulas (current + deprecated)
├── quotes/             Templates + completed quotes
├── scripts/            Quote calculator tools
└── README.md           This file
```

## How It Works

This project is designed to be fed data over time. Every job quote, vendor conversation, or pricing insight the user shares gets absorbed here. The formula adapts as more data points come in.

### Current Formula

Vendor's verbal formula (as of 2026-05-08):
```
Unit Price = (Material_Upcharge + Bed_Price + Second_Side_If_Applicable) / Pieces_Per_Sheet
```

See `formulas/current-formula.md` for full breakdown.

### Material Costs

Wholesale pricing from actual vendors (E&T, Piedmont Plastics, Testrite, Lindenmeyer). See `pricing_data/material_costs.json`.

## Data Sources

- Artistic Group pricing sheet (converted from XLSX/PDF)
- Vendor text conversations (screenshots)
- Direct job quotes from vendor

## Auto-Storage Rule

Any print job data the user shares — specs, vendor quotes, pricing info — gets saved here automatically with dated filenames. No asking permission.

## Status

Active. Continuously updated as new data arrives.
