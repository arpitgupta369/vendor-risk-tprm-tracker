# Vendor Risk (TPRM) Tracker

**A Flask + SQLite third-party risk management tool: register vendors, run a weighted security questionnaire, auto-score risk into Critical/High/Medium/Low tiers, and track review-due dates on a dashboard.**

## Why this project

Third-party and vendor risk management (TPRM) was a standing part of my **GRC Analyst** role — assessing suppliers, running security questionnaires, and keeping review cadences on track. Doing that in spreadsheets breaks down fast: scoring is inconsistent, tiers are subjective, and nobody notices a review is overdue until an auditor asks. This app turns the questionnaire into a **repeatable, weighted scoring engine**: every vendor is scored the same way, the tier and next review date fall out automatically, and the dashboard surfaces overdue reviews and the riskiest vendors at a glance. It maps directly to the kind of supplier-assurance workflow ISO 27001 A.5.19–A.5.22 expects.

## Features

- **Vendor register CRUD** — create, view, edit, and delete vendors.
- **Weighted security questionnaire** — 10 questions (data sensitivity, system access, certification, MFA, encryption, incident history, subprocessors, criticality, BCP/DR, contractual clauses), each weighted, each answer carrying a risk value.
- **Automatic risk scoring** — a normalised 0–100 score with tier assignment: Critical (≥70), High (≥50), Medium (≥30), Low (<30).
- **Review cadence** — review-due date computed from the tier (Critical 90 days → Low 365 days); overdue reviews are flagged.
- **Dashboard** — portfolio KPIs (vendor count, average score, tier counts, overdue reviews) plus a sortable risk-ranked vendor table, rendered with Jinja2 templates.
- **`seed.py`** — loads 3 realistic sample vendors so the app is populated the moment it starts.

## Tech stack

- Python 3.8+, Flask (web + Jinja2 templates), SQLite (standard-library `sqlite3`).
- The data + scoring layer (`tprm.py`) is pure standard library and can be used/tested without Flask.

## Installation

```bash
git clone https://github.com/arpitgupta369/vendor-risk-tprm-tracker.git
cd vendor-risk-tprm-tracker
pip install -r requirements.txt
```

## Usage

```bash
python seed.py      # creates tprm.db and loads 3 sample vendors
python app.py       # starts the server
# open http://127.0.0.1:5000
```

Expected `seed.py` output:

```
Seeding sample vendors...

  [1] CloudHost Analytics Pvt Ltd  score  73.5 -> Critical (review due 2026-04-15)
  [2] SecurePay Gateway            score  33.1 -> Medium   (review due 2026-11-26)
  [3] OfficePrint Supplies         score  44.1 -> Medium   (review due 2026-08-17)

Portfolio: 3 vendors, avg score 50.2 | tiers {'Critical': 1, 'High': 0, 'Medium': 2, 'Low': 0} | overdue 1
```

From the dashboard you can add a vendor, fill in the questionnaire, and the score/tier/review-due date are computed on save.

## Project structure

```
vendor-risk-tprm-tracker/
├── app.py                  # Flask routes (dashboard + vendor CRUD)
├── tprm.py                 # SQLite schema, questionnaire, scoring engine (stdlib)
├── seed.py                 # loads 3 sample vendors
├── templates/
│   ├── base.html           # layout + styling
│   ├── dashboard.html      # KPIs + vendor table
│   ├── vendor_form.html    # add / edit questionnaire form
│   └── vendor_detail.html  # vendor detail + responses
├── requirements.txt        # Flask
├── README.md
├── LICENSE
└── .gitignore
```

## Disclaimer

This tool is provided for **educational and authorised internal risk-management use only**. The questionnaire, weights, and tier thresholds are a reasonable default starting point and should be tuned to your organisation's risk appetite and regulatory context before operational use. It is a management aid, not a substitute for a formal third-party assurance programme.

---

Built by **Arpit Gupta** — [LinkedIn](https://linkedin.com/in/arpit-gupta-060b302a7/) · [GitHub](https://github.com/arpitgupta369)
