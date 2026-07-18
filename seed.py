#!/usr/bin/env python3
"""
seed.py - initialise the SQLite database and load 3 sample vendors.

Run this once before starting the app:

    python seed.py
    python app.py

Uses only the standard library (no Flask needed to seed).
"""

import os

import tprm


SAMPLE_VENDORS = [
    {
        "name": "CloudHost Analytics Pvt Ltd",
        "category": "Cloud / SaaS analytics",
        "contact_email": "security@cloudhost.example",
        "description": "Hosts the public-health MIS dashboards and processes citizen PII.",
        "last_review_date": "2026-01-15",
        "answers": {
            "data_sensitivity": 4, "system_access": 4, "certification": 2,
            "mfa": 2, "encryption": 2, "incident_history": 2,
            "subprocessors": 4, "criticality": 4, "bcp_dr": 2, "contract": 2,
        },
    },
    {
        "name": "SecurePay Gateway",
        "category": "Payment processor",
        "contact_email": "compliance@securepay.example",
        "description": "PCI-DSS payment gateway; ISO 27001 and SOC 2 certified.",
        "last_review_date": "2026-03-01",
        "answers": {
            "data_sensitivity": 4, "system_access": 2, "certification": 0,
            "mfa": 0, "encryption": 0, "incident_history": 0,
            "subprocessors": 1, "criticality": 3, "bcp_dr": 0, "contract": 0,
        },
    },
    {
        "name": "OfficePrint Supplies",
        "category": "Facilities / stationery",
        "contact_email": "accounts@officeprint.example",
        "description": "Non-technical supplier of office consumables; no system access.",
        "last_review_date": "2025-11-20",
        "answers": {
            "data_sensitivity": 1, "system_access": 0, "certification": 4,
            "mfa": 4, "encryption": 2, "incident_history": 2,
            "subprocessors": 0, "criticality": 1, "bcp_dr": 2, "contract": 2,
        },
    },
]


def main():
    # Fresh start so re-running seed is idempotent.
    if os.path.exists(tprm.DB_PATH):
        os.remove(tprm.DB_PATH)
    tprm.init_db()

    print("Seeding sample vendors...\n")
    for v in SAMPLE_VENDORS:
        vid = tprm.create_vendor(
            v["name"], v["category"], v["contact_email"], v["description"],
            v["answers"], v["last_review_date"])
        vendor = tprm.get_vendor(vid)
        print(f"  [{vid}] {vendor['name']:<28} "
              f"score {vendor['risk_score']:>5} -> {vendor['tier']:<8} "
              f"(review due {vendor['review_due_date']})")

    stats = tprm.portfolio_stats()
    print("\nPortfolio:", stats["total"], "vendors,",
          "avg score", stats["avg_score"], "| tiers", stats["by_tier"],
          "| overdue", stats["overdue"])
    print("\nDatabase written to", tprm.DB_PATH)
    print("Now run:  python app.py   then open http://127.0.0.1:5000")


if __name__ == "__main__":
    main()
