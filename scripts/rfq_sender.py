#!/usr/bin/env python3
"""
RFQ Sender — Print Broker Competitive Quote Solicitation Tool
================================================================
PREVIEW FIRST, SEND ONLY ON APPROVAL.

Sends identical RFQs to competitor sign/print shops to collect
pricing benchmarks. Always shows a preview of what WOULD be sent
before asking for explicit per-company confirmation.

Usage:
    # Preview mode (default — safe, nothing sent):
    python rfq_sender.py --material "Foam Board" --width 24 --height 36 --qty 10

    # With double-sided flag:
    python rfq_sender.py --material "Coroplast" --width 18 --height 24 --qty 25 --double-sided

    # Send mode (after preview approval):
    python rfq_sender.py --material "Foam Board" --width 24 --height 36 --qty 10 --send

    # Target specific companies only:
    python rfq_sender.py --material "PVC" --width 24 --height 36 --qty 5 --companies "Signs NYC,Gorilla Printing"

    # Dry-run with full debug output:
    python rfq_sender.py --material "Dibond" --width 48 --height 96 --qty 2 --verbose
"""

import argparse
import re
import sys
import time
import json
import hashlib
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests

# ═══════════════════════════════════════════════════════════════════════════════
# SENDER IDENTITY CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════
# Realistic but generic sender identity — not traceable as "Kyle the broker."
# Used as the contact person submitting RFQs. These are fictitious details
# designed to look like a normal small business inquiry.

SENDER = {
    "first_name": "Michael",
    "last_name": "Torres",
    "full_name": "Michael Torres",
    "email": "mtorres.designs@gmail.com",
    "phone": "(212) 555-0183",          # NYC area code, fictitious
    "company": "Torres Creative LLC",    # Generic design/marketing company name
    "address": "45 W 34th St, Suite 702, New York, NY 10001",  # Midtown generic
}

# ═══════════════════════════════════════════════════════════════════════════════
# REQUEST SESSION
# ═══════════════════════════════════════════════════════════════════════════════

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
})


# ═══════════════════════════════════════════════════════════════════════════════
# COMPANY CONFIGURATIONS
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class CompanyForm:
    """Configuration for a company's quote form."""
    name: str
    form_url: str
    form_type: str           # "wpforms", "gravity", "custom"
    form_id: Optional[str]   # WPForms form ID or Gravity Forms form ID
    captcha: bool
    tier: int                # 1=best, 2=good, 3=secondary
    notes: str = ""
    # Field mappings: label -> (field_name, required, field_type, extra)
    field_map: dict = field(default_factory=dict)


# Known form configurations (discovered via HTML analysis)
COMPANIES: dict[str, CompanyForm] = {
    "Signs NYC": CompanyForm(
        name="Signs NYC",
        form_url="https://signsny.com/request-a-quote",
        form_type="wpforms",
        form_id="75939",
        captcha=False,
        tier=1,
        notes="Has wholesale division. Best target for broker RFQs.",
        field_map={
            "full_name":         ("wpforms[fields][1]",  True,  "text",     ""),
            "email":             ("wpforms[fields][2]",  True,  "email",    ""),
            "phone":             ("wpforms[fields][5]",  True,  "tel",      ""),
            "timeframe":         ("wpforms[fields][22]", True,  "select",   "Short Term 1-3 months"),
            "address":           ("wpforms[fields][25]", False, "text",     ""),
            "email_name_file":   ("wpforms[fields][6]",  False, "text",     ""),
            "special_instructions": ("wpforms[fields][3]", True, "textarea", ""),
            "file_upload":       ("wpforms_75939_9",     False, "file",     ""),
        },
    ),

    "Printing Mall": CompanyForm(
        name="Printing Mall",
        form_url="https://printingmall.com/get-a-quote/",
        form_type="wpforms",
        form_id="984",
        captcha=True,   # Has reCAPTCHA v2! May block automated submission.
        tier=1,
        notes="TRADE ONLY. Built for resellers. ⚠️ Has reCAPTCHA v2 — may need manual submission.",
        field_map={
            "full_name":         ("wpforms[fields][1]",  True,  "text",     ""),
            "company":           ("wpforms[fields][4]",  True,  "text",     ""),
            "email":             ("wpforms[fields][2]",  True,  "email",    ""),
            "phone":             ("wpforms[fields][5]",  True,  "tel",      ""),
            "product_type":      ("wpforms[fields][9]",  False, "select",   "Foam Board Signs"),
            "dimensions_qty":    ("wpforms[fields][10]", False, "text",     ""),
            "project_desc":      ("wpforms[fields][3]",  True,  "textarea", ""),
            "file_upload":       ("wpforms_984_6",       False, "file",     ""),
        },
    ),

    "Gorilla Printing": CompanyForm(
        name="Gorilla Printing",
        form_url="https://gorillaprinting.com/custom-quote/",
        form_type="gravity",
        form_id="6",
        captcha=False,
        tier=2,
        notes="Retail-focused but good for competitive benchmarking. Same-day large format.",
        field_map={
            "full_name":         ("input_1",  True,  "text",     ""),
            "company_phone":     ("input_2",  False, "text",     ""),
            "email":             ("input_3",  True,  "email",    ""),
            "phone":             ("input_4",  False, "tel",      ""),
            "date_required":     ("input_13", True,  "text",     ""),
            "description":       ("input_11", False, "textarea", ""),
            "file_upload":       ("input_10", False, "file",     ""),
        },
    ),

    "Thomas Group Printing": CompanyForm(
        name="Thomas Group Printing",
        form_url="https://thomasgroupprinting.com/quote/",
        form_type="gravity",
        form_id="9",
        captcha=False,
        tier=2,
        notes="Established NYC commercial printer since 1912. Family-owned.",
        field_map={
            "full_name":          ("input_1",  True,  "text",     ""),
            "email":              ("input_3",  True,  "email",    ""),
            "phone":              ("input_4",  True,  "tel",      ""),
            "company":            ("input_5",  False, "text",     ""),
            "url":                ("input_7",  False, "text",     ""),
            "product_type":       ("input_9",  False, "select",   "Posters"),
            "quantity":           ("input_11", False, "textarea", ""),
            "description":        ("input_11", True,  "textarea", ""),  # same field
        },
    ),

    "Daffodil Print": CompanyForm(
        name="Daffodil Print",
        form_url="https://www.daffodilprint.com/quote_create.php",
        form_type="custom",
        form_id=None,
        captcha=False,
        tier=2,
        notes="Same-day printing (less than 8 hrs). Custom e-commerce platform.",
        field_map={
            "firstname":    ("firstname",    True,  "text",     ""),
            "lastname":     ("lastname",     True,  "text",     ""),
            "email":        ("email",        True,  "email",    ""),
            "phonenumber":  ("phonenumber",  True,  "tel",      ""),
            "comment_agree":("comment_agree",False, "checkbox", "1"),
            "quote_title":  ("quote_title",  False, "text",     ""),
            "quote_type":   ("quote_type",   False, "select",   "signs"),
        },
    ),

    "Brooklyn Signs": CompanyForm(
        name="Brooklyn Signs",
        form_url="https://www.brooklynsigns.com/request-a-quote",
        form_type="wpforms",
        form_id=None,
        captcha=True,  # reCAPTCHA v2 — hard blocker
        tier=1,
        notes="⚠️ HAS reCAPTCHA v2 — automated submission WILL FAIL. Preview only.",
        field_map={
            "first_name":     ("wpforms[fields][1]",  True,  "text",     ""),
            "last_name":      ("wpforms[fields][2]",  True,  "text",     ""),
            "email":          ("wpforms[fields][3]",  True,  "email",    ""),
            "phone":          ("wpforms[fields][4]",  True,  "tel",      ""),
            "company":        ("wpforms[fields][5]",  False, "text",     ""),
            "project_desc":   ("wpforms[fields][6]",  False, "textarea", ""),
        },
    ),
}


# ═══════════════════════════════════════════════════════════════════════════════
# RFQ TEMPLATE ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def build_rfq_message(material: str, width: str, height: str, qty: str,
                      double_sided: bool = False) -> str:
    """Build the standardized RFQ message text."""
    sides = "double-sided" if double_sided else "single-sided"
    return (
        f"Hi, I'm looking for a quote on {qty} pieces of {width}\"x{height}\" "
        f"{material}, {sides}. Standard turnaround. "
        f"Please include pricing per piece and total, plus any setup fees. Thanks."
    )


def build_full_rfq(material: str, width: str, height: str, qty: str,
                   double_sided: bool = False) -> dict:
    """Build the complete RFQ data structure."""
    sides = "double-sided" if double_sided else "single-sided"
    return {
        "material": material,
        "width": width,
        "height": height,
        "qty": qty,
        "double_sided": double_sided,
        "sides": sides,
        "message": build_rfq_message(material, width, height, qty, double_sided),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# FORM DISCOVERY ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def fetch_form_page(url: str, timeout: int = 20) -> tuple[str, str]:
    """Fetch a form page and return (html, final_url)."""
    resp = SESSION.get(url, timeout=timeout, allow_redirects=True)
    resp.raise_for_status()
    return resp.text, resp.url


def discover_form_fields(html: str, base_url: str) -> dict:
    """
    Dynamically discover form fields from HTML.
    Returns a dict of {field_name: (label, field_type, required)}.
    """
    discovered = {}

    # Find all form tags
    form_match = re.search(r'<form[^>]*action="([^"]*)"[^>]*>', html)
    form_action = form_match.group(1) if form_match else base_url

    # Extract input fields
    for match in re.finditer(
        r'<(input|select|textarea)\b[^>]*>',
        html, re.IGNORECASE
    ):
        tag = match.group(0)
        tag_type = match.group(1).lower()
        name_match = re.search(r'name="([^"]+)"', tag)
        if not name_match:
            continue
        name = name_match.group(1)

        # Skip hidden/submit/csrf/honeypot fields
        if re.search(r'type="(?:hidden|submit|button|image)"', tag, re.IGNORECASE):
            continue
        if name.lower() in ('submit', 'csrf', 'nonce', 'token',
                             'g-recaptcha-response', 'ak_js', 'ak_hp_textarea'):
            continue
        if 'honeypot' in name.lower() or 'ak_' in name:
            continue

        required = bool(re.search(r'required|aria-required="true"', tag, re.IGNORECASE))
        ftype = tag_type

        discovered[name] = {
            "name": name,
            "type": ftype,
            "required": required,
            "label": _guess_label(name),
        }

    return discovered


def _guess_label(field_name: str) -> str:
    """Guess a human-readable label from a field name."""
    # Remove common prefixes
    name = re.sub(r'^(wpforms\[fields\]\[|input_|wpforms_\d+_)\d*', '', field_name)
    # Remove brackets
    name = re.sub(r'[\[\]]', ' ', name)
    # Convert underscores/camelCase to spaces
    name = re.sub(r'_+', ' ', name)
    name = re.sub(r'([a-z])([A-Z])', r'\1 \2', name)
    # Title case
    name = name.strip().title()
    return name if name else field_name


# ═══════════════════════════════════════════════════════════════════════════════
# PAYLOAD BUILDER
# ═══════════════════════════════════════════════════════════════════════════════

def build_payload(company: CompanyForm, rfq: dict) -> dict:
    """
    Build the POST payload for a company's form based on the RFQ data.
    Returns a dict of field_name → value.
    """
    payload = {}
    sides = "double-sided" if rfq["double_sided"] else "single-sided"

    # Build dimension + qty string
    dims_qty = f'{rfq["width"]}"x{rfq["height"]}" — {rfq["qty"]} pcs, {sides}'

    # Build detailed project description
    project_details = (
        f"Material: {rfq['material']}\n"
        f"Dimensions: {rfq['width']}\" x {rfq['height']}\"\n"
        f"Quantity: {rfq['qty']} pieces\n"
        f"Sides: {sides}\n"
        f"Turnaround: Standard (not rush)\n\n"
        f"{rfq['message']}"
    )

    for label_key, (field_name, required, ftype, default_val) in company.field_map.items():
        if ftype in ("file",):
            continue  # Skip file uploads — manual step

        # Map the human label to appropriate sender data
        value = _resolve_field_value(label_key, company, rfq, project_details, dims_qty, default_val)
        if value:
            payload[field_name] = value

    # Add form system hidden fields based on type
    if company.form_type == "wpforms" and company.form_id:
        payload["wpforms[id]"] = company.form_id
        payload["wpforms[post_id]"] = company.form_id
        payload["page_title"] = "Request a Quote"
        payload["page_url"] = company.form_url
        payload["url_referer"] = ""
        payload["wpforms[submit]"] = "Submit"

    if company.form_type == "gravity" and company.form_id:
        payload["gform_submit"] = company.form_id
        payload["is_submit_6"] = "1" if company.form_id == "6" else ""  # Gorilla-specific
        payload["gform_unique_id"] = ""
        payload["state_6"] = hashlib.md5(
            f"{company.form_id}{int(time.time())}".encode()
        ).hexdigest()[:8] if company.form_id == "6" else ""

    return payload


def _resolve_field_value(label_key: str, company: CompanyForm,
                         rfq: dict, project_details: str,
                         dims_qty: str, default_val: str) -> Optional[str]:
    """Map a field label to the appropriate sender/RFQ value."""
    key_lower = label_key.lower()

    # Name fields
    if key_lower in ("full_name", "fullname", "first_name", "firstname"):
        if "first" in key_lower:
            return SENDER["first_name"]
        if "last" in key_lower:
            return SENDER["last_name"]
        return SENDER["full_name"]

    if key_lower in ("last_name", "lastname"):
        return SENDER["last_name"]

    # Email
    if key_lower in ("email", "email_address"):
        return SENDER["email"]

    # Phone
    if key_lower in ("phone", "phonenumber", "phone_number", "tel"):
        return SENDER["phone"]

    # Company
    if key_lower in ("company", "company_name", "organization"):
        return SENDER["company"]

    # Address
    if key_lower in ("address", "job_site_address", "street"):
        return SENDER["address"]

    # Timeframe
    if key_lower in ("timeframe", "deadline", "date_required"):
        return "Standard (1-2 weeks)"

    # Product type selection
    if key_lower in ("product_type",):
        return default_val or "Custom Signs"

    # Quote title / type
    if key_lower in ("quote_title", "quote_type", "subject"):
        return f"Quote Request: {rfq['material']} {rfq['width']}\"x{rfq['height']}\""

    # Dimensions + Qty combined
    if key_lower in ("dimensions_qty", "dimensions_quantity", "size_quantity"):
        return dims_qty

    # Project description / special instructions
    if key_lower in ("special_instructions", "project_desc", "description",
                     "project_description", "message", "comments", "quantity"):
        return project_details

    # URL
    if key_lower in ("url", "website"):
        return ""

    # Comment agree / checkbox
    if key_lower in ("comment_agree",):
        return default_val or "1"

    # Catch-all for unmapped fields
    return default_val if default_val else ""


# ═══════════════════════════════════════════════════════════════════════════════
# DISPLAY / PREVIEW ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

HEADER = "=" * 72
SUBHEADER = "-" * 72


def print_preview(company: CompanyForm, rfq: dict, payload: dict,
                  form_action: str, verbose: bool = False):
    """Print a detailed preview of what would be sent to a company."""
    print(f"\n{HEADER}")
    print(f"  COMPANY: {company.name}")
    print(f"  FORM URL: {company.form_url}")
    print(f"  FORM TYPE: {company.form_type.upper()}")
    print(f"  TIER: {company.tier} | CAPTCHA: {'⚠️  YES' if company.captcha else '✓  No'}")
    if company.notes:
        print(f"  NOTES: {company.notes}")
    print(f"{HEADER}")

    # RFQ Summary
    print(f"\n  📋 RFQ SPECS:")
    print(f"     Material:      {rfq['material']}")
    print(f"     Dimensions:    {rfq['width']}\" x {rfq['height']}\"")
    print(f"     Quantity:      {rfq['qty']} pieces")
    print(f"     Sides:         {rfq['sides']}")

    print(f"\n  ✉️  RFQ MESSAGE:")
    for line in rfq['message'].split('\n'):
        print(f"     {line}")

    # Sender Info
    print(f"\n  👤 SENDER IDENTITY:")
    print(f"     Name:          {SENDER['full_name']}")
    print(f"     Email:         {SENDER['email']}")
    print(f"     Phone:         {SENDER['phone']}")
    print(f"     Company:       {SENDER['company']}")

    # Form fields to be filled
    print(f"\n  📝 FORM FIELDS TO BE SUBMITTED:")
    print(f"     Action URL:    {form_action}")

    for label_key, (field_name, required, ftype, _) in company.field_map.items():
        value = payload.get(field_name, "")
        if ftype == "file":
            value = "[FILE UPLOAD — must attach manually]"
        req_marker = " *" if required else ""
        label_display = label_key.replace("_", " ").title()
        print(f"     {label_display:<22s} [{ftype:<8s}]{req_marker:<3s} → {value}")

    # Hidden / system fields
    hidden_fields = {k: v for k, v in payload.items()
                     if not any(k == fn for fn, *_ in company.field_map.values())}
    if hidden_fields and verbose:
        print(f"\n  🔒 SYSTEM/HIDDEN FIELDS:")
        for k, v in sorted(hidden_fields.items()):
            print(f"     {k:<30s} → {v}")

    # Captcha warning
    if company.captcha:
        print(f"\n  ⚠️  CAPTCHA WARNING: This form has CAPTCHA protection.")
        print(f"     Automated submission will likely FAIL.")
        print(f"     Consider submitting this one manually.")

    print(f"\n{SUBHEADER}")


# ═══════════════════════════════════════════════════════════════════════════════
# SUBMISSION ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def submit_rfq(company: CompanyForm, payload: dict, form_action: str,
               dry_run: bool = False) -> dict:
    """
    Submit the RFQ to the company's form.
    Returns a dict with success/error info.
    """
    if dry_run:
        return {"success": True, "dry_run": True, "status_code": None}

    if company.captcha:
        return {
            "success": False,
            "error": "CAPTCHA detected — automated submission blocked",
            "status_code": None,
        }

    try:
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": urlparse(company.form_url).scheme + "://" + urlparse(company.form_url).netloc,
            "Referer": company.form_url,
        }

        # For WPForms, use the AJAX endpoint
        if company.form_type == "wpforms":
            ajax_url = urljoin(company.form_url, "/wp-admin/admin-ajax.php")
            resp = SESSION.post(
                ajax_url,
                data={
                    "action": "wpforms_submit",
                    **payload,
                },
                headers=headers,
                timeout=30,
            )
        else:
            resp = SESSION.post(
                form_action,
                data=payload,
                headers=headers,
                timeout=30,
            )

        return {
            "success": resp.status_code in (200, 201, 302),
            "status_code": resp.status_code,
            "response_preview": resp.text[:500] if resp.text else "",
        }

    except requests.RequestException as e:
        return {
            "success": False,
            "error": str(e),
            "status_code": None,
        }


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN APPLICATION
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="RFQ Sender — Print Broker Competitive Quote Solicitation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Preview mode (safe, nothing sent):
  python rfq_sender.py --material "Foam Board" --width 24 --height 36 --qty 10

  # Double-sided:
  python rfq_sender.py --material "Coroplast" --width 18 --height 24 --qty 25 --double-sided

  # Send mode (with per-company approval):
  python rfq_sender.py --material "PVC" --width 24 --height 36 --qty 5 --send

  # Target specific companies only:
  python rfq_sender.py --material "Dibond" --width 48 --height 96 --qty 2 --companies "Signs NYC,Gorilla Printing"
        """,
    )
    parser.add_argument("--material", "-m", required=True,
                        help="Material type (e.g., 'Foam Board', 'Coroplast', 'PVC', 'Dibond')")
    parser.add_argument("--width", "-w", required=True,
                        help="Width in inches (e.g., 24)")
    parser.add_argument("--height", "-H", dest="height_arg", required=True,
                        help="Height in inches (e.g., 36)")
    parser.add_argument("--qty", "-q", required=True,
                        help="Quantity of pieces")
    parser.add_argument("--double-sided", "-d", action="store_true", default=False,
                        help="Request double-sided printing")
    parser.add_argument("--send", "-s", action="store_true", default=False,
                        help="Send RFQs after preview approval (default: preview only)")
    parser.add_argument("--companies", "-c", type=str, default="",
                        help="Comma-separated list of companies to target "
                             "(default: all 5 primary targets)")
    parser.add_argument("--verbose", "-v", action="store_true", default=False,
                        help="Show verbose output including hidden fields")
    parser.add_argument("--tier", "-t", type=int, default=0,
                        help="Only target companies at or above this tier (1-3)")
    parser.add_argument("--list-companies", action="store_true", default=False,
                        help="List all known companies and exit")
    parser.add_argument("--dry-run", action="store_true", default=False,
                        help="Simulate submission without actually POSTing")

    args = parser.parse_args()

    # List companies mode
    if args.list_companies:
        print(f"\n{'='*72}")
        print("  KNOWN COMPANIES FOR RFQ SUBMISSION")
        print(f"{'='*72}")
        for name, comp in sorted(COMPANIES.items(), key=lambda x: (x[1].tier, x[0])):
            captcha_str = "⚠️  CAPTCHA" if comp.captcha else "✓  No captcha"
            print(f"  [{comp.tier}] {name:<30s} {captcha_str:<18s} {comp.form_type}")
            if comp.notes:
                print(f"       {comp.notes}")
        print()
        return 0

    # Build RFQ
    rfq = build_full_rfq(args.material, args.width, args.height_arg,
                         args.qty, args.double_sided)

    # Select companies
    if args.companies:
        target_names = [n.strip() for n in args.companies.split(",")]
        targets = {}
        for name in target_names:
            if name in COMPANIES:
                targets[name] = COMPANIES[name]
            else:
                print(f"⚠️  Unknown company: '{name}'. Skipping.")
                print(f"   Known companies: {', '.join(sorted(COMPANIES.keys()))}")
        if not targets:
            print("ERROR: No valid companies selected.")
            return 1
    elif args.tier > 0:
        targets = {n: c for n, c in COMPANIES.items() if c.tier <= args.tier}
    else:
        # Default: Tier 1 + Tier 2 companies without captcha
        targets = {n: c for n, c in COMPANIES.items()
                   if c.tier <= 2 and not c.captcha}

    if not targets:
        print("ERROR: No companies matched the filter criteria.")
        return 1

    print(f"\n{'='*72}")
    print(f"  PRINT BROKER RFQ SENDER")
    print(f"  Mode: {'SEND (after approval)' if args.send else 'PREVIEW ONLY'}")
    print(f"  Companies: {len(targets)} selected")
    print(f"  RFQ: {rfq['qty']}x {rfq['width']}\"x{rfq['height']}\" {rfq['material']} ({rfq['sides']})")
    print(f"{'='*72}")

    # Phase 1: Preview all companies
    print(f"\n{'─'*72}")
    print(f"  PHASE 1: PREVIEW — Showing what WOULD be submitted")
    print(f"  (Nothing has been sent yet)")
    print(f"{'─'*72}")

    previews = {}
    for name, company in targets.items():
        # Determine form action URL
        form_action = company.form_url
        if company.form_type == "wpforms":
            form_action = urljoin(company.form_url, "/wp-admin/admin-ajax.php")

        # Build payload
        payload = build_payload(company, rfq)

        # Display preview
        print_preview(company, rfq, payload, form_action, verbose=args.verbose)
        previews[name] = (company, payload, form_action)

    # Phase 2: Send (if --send flag)
    if not args.send:
        print(f"\n{'─'*72}")
        print(f"  PREVIEW COMPLETE. No RFQs were sent.")
        print(f"  To send after approval, re-run with --send flag:")
        print(f"  python rfq_sender.py --material '{args.material}' "
              f"--width {args.width} --height {args.height_arg} "
              f"--qty {args.qty}{' --double-sided' if args.double_sided else ''} --send")
        print(f"{'─'*72}")
        return 0

    # ── Send Phase ──
    print(f"\n{'─'*72}")
    print(f"  PHASE 2: SEND — Per-company approval required")
    print(f"  Type 'y' to approve sending, 'n' to skip, 'q' to quit entirely")
    print(f"{'─'*72}")

    results = {}
    for name, (company, payload, form_action) in previews.items():
        print(f"\n  ➤ Send to: {name}? [y/n/q]: ", end="", flush=True)

        try:
            choice = input().strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n  Interrupted. No more RFQs will be sent.")
            break

        if choice == 'q':
            print("  Quitting. Remaining RFQs not sent.")
            break
        elif choice == 'y':
            print(f"  Sending to {name}...", end=" ", flush=True)
            result = submit_rfq(company, payload, form_action,
                                dry_run=args.dry_run)
            results[name] = result

            if result.get("success"):
                if result.get("dry_run"):
                    print("✓ [DRY RUN — not actually sent]")
                else:
                    print(f"✓ [HTTP {result.get('status_code', '?')}]")
            else:
                error = result.get("error", "Unknown error")
                print(f"✗ FAILED: {error}")
        else:
            print(f"  ⊘ Skipped {name}.")
            results[name] = {"success": False, "skipped": True}

    # Summary
    print(f"\n{'─'*72}")
    print(f"  RESULTS SUMMARY:")
    sent = sum(1 for r in results.values() if r.get("success"))
    skipped = sum(1 for r in results.values() if r.get("skipped"))
    failed = sum(1 for r in results.values()
                 if not r.get("success") and not r.get("skipped"))
    print(f"    Sent: {sent}  |  Skipped: {skipped}  |  Failed: {failed}")
    print(f"{'─'*72}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
