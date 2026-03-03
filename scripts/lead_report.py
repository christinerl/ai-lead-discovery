#!/usr/bin/env python3
"""
Quick quality report for generated leads (no pandas required).

Usage:
  .venv/bin/python scripts/lead_report.py
  .venv/bin/python scripts/lead_report.py --glob "leads_by_city/*.csv"
"""

from __future__ import annotations

import argparse
import csv
import glob
import statistics


def _to_int(v) -> int:
    try:
        return int(float(str(v).strip()))
    except Exception:
        return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", default="leads_by_city/*.csv", help="CSV glob to inspect")
    ap.add_argument("--top", type=int, default=15, help="Show top N leads by score")
    args = ap.parse_args()

    files = sorted(glob.glob(args.glob))
    if not files:
        print(f"No files matched: {args.glob}")
        return 2

    rows = []
    for fp in files:
        with open(fp, newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            for row in r:
                row["_file"] = fp
                rows.append(row)

    if not rows:
        print(f"Matched {len(files)} file(s) but found 0 rows.")
        return 0

    scores = [_to_int(r.get("ICP Score")) for r in rows]
    email_ok = sum(1 for r in rows if (r.get("Email") or "").strip())
    form_ok = sum(1 for r in rows if (r.get("Has Contact Form") or "").strip().lower() in ("yes", "true", "1"))
    ecom_ok = sum(1 for r in rows if (r.get("Has E-commerce") or "").strip().lower() in ("yes", "true", "1"))

    print(f"Files: {len(files)}")
    print(f"Rows: {len(rows)}")
    if scores:
        print(
            "Score min/median/mean/max:",
            min(scores),
            statistics.median(scores),
            round(statistics.mean(scores), 2),
            max(scores),
        )
    print(f"Ecommerce coverage: {ecom_ok}/{len(rows)} ({ecom_ok/len(rows):.1%})")
    print(f"Email coverage: {email_ok}/{len(rows)} ({email_ok/len(rows):.1%})")
    print(f"Contact form coverage: {form_ok}/{len(rows)} ({form_ok/len(rows):.1%})")

    print("\nTop leads:")
    top = sorted(rows, key=lambda r: _to_int(r.get("ICP Score")), reverse=True)[: args.top]
    for i, r in enumerate(top, 1):
        score = _to_int(r.get("ICP Score"))
        name = (r.get("Business Name") or "").strip()
        site = (r.get("Website") or "").strip()
        email = (r.get("Email") or "").strip()
        form = (r.get("Has Contact Form") or "").strip()
        city = (r.get("City") or "").strip()
        platform = (r.get("Platform") or "").strip()
        sku = (r.get("SKU Count") or "").strip()
        print(
            f"{i:02d} score={score:3d} email={'Y' if email else 'N'} form={form or 'No':3} "
            f"platform={platform or '(unknown)'} sku={sku or '?'} city={city} name={name[:48]} url={site}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

