"""
tprm.py - core TPRM data + scoring layer (standard library only)
================================================================

This module holds everything that does NOT depend on Flask so that seed.py and
the scoring logic can be exercised without a web server:

    * the SQLite schema and connection helper
    * the weighted security questionnaire definition
    * the risk-scoring engine (weighted score -> 0-100 -> tier)
    * vendor CRUD helpers
    * review-due-date calculation driven by the resulting tier

app.py imports this module for the Flask routes.
"""

import json
import os
import sqlite3
from datetime import date, datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "tprm.db")

# --------------------------------------------------------------------------- #
# Weighted security questionnaire
# Each question has a weight and options mapping a label to a risk value (0-4).
# Higher risk value = weaker security posture = more risk.
# --------------------------------------------------------------------------- #
QUESTIONNAIRE = [
    {"id": "data_sensitivity", "weight": 5,
     "text": "Sensitivity of data the vendor will process",
     "options": [("None", 0), ("Internal only", 1), ("Confidential", 3), ("Regulated PII / financial", 4)]},
    {"id": "system_access", "weight": 4,
     "text": "Level of access to our systems / network",
     "options": [("None", 0), ("Limited / read-only", 2), ("Privileged / admin", 4)]},
    {"id": "certification", "weight": 4,
     "text": "Independent security certification held",
     "options": [("ISO 27001 / SOC 2", 0), ("In progress", 2), ("None", 4)]},
    {"id": "mfa", "weight": 3,
     "text": "Multi-factor authentication enforced",
     "options": [("Enforced everywhere", 0), ("Partial", 2), ("Not enforced", 4)]},
    {"id": "encryption", "weight": 3,
     "text": "Encryption of data at rest and in transit",
     "options": [("Both encrypted", 0), ("Partial", 2), ("None", 4)]},
    {"id": "incident_history", "weight": 3,
     "text": "Incident response maturity and breach history",
     "options": [("Tested IR, no breaches", 0), ("IR plan untested", 2), ("Prior breach / no IR", 4)]},
    {"id": "subprocessors", "weight": 2,
     "text": "Use and disclosure of subprocessors (fourth parties)",
     "options": [("None used", 0), ("Disclosed & vetted", 1), ("Undisclosed", 4)]},
    {"id": "criticality", "weight": 5,
     "text": "Business criticality of the service",
     "options": [("Low", 1), ("Medium", 2), ("High", 3), ("Mission critical", 4)]},
    {"id": "bcp_dr", "weight": 2,
     "text": "Business continuity / disaster recovery",
     "options": [("Tested BCP/DR", 0), ("Documented, untested", 2), ("None", 4)]},
    {"id": "contract", "weight": 3,
     "text": "Security clauses / data protection agreement in contract",
     "options": [("In place", 0), ("Partial", 2), ("None", 4)]},
]

MAX_WEIGHTED = sum(q["weight"] * 4 for q in QUESTIONNAIRE)

# Review cadence (days) by tier.
REVIEW_DAYS = {"Critical": 90, "High": 180, "Medium": 270, "Low": 365}


# --------------------------------------------------------------------------- #
# Scoring
# --------------------------------------------------------------------------- #
def score_answers(answers):
    """answers: {question_id: risk_value}. Returns (risk_score_0_100, tier)."""
    weighted = 0
    for q in QUESTIONNAIRE:
        val = int(answers.get(q["id"], 0))
        weighted += q["weight"] * val
    risk = round(weighted / MAX_WEIGHTED * 100, 1)
    return risk, tier_for(risk)


def tier_for(risk):
    if risk >= 70:
        return "Critical"
    if risk >= 50:
        return "High"
    if risk >= 30:
        return "Medium"
    return "Low"


def review_due(last_review, tier):
    if isinstance(last_review, str):
        last_review = datetime.strptime(last_review, "%Y-%m-%d").date()
    return (last_review + timedelta(days=REVIEW_DAYS[tier])).isoformat()


# --------------------------------------------------------------------------- #
# Database
# --------------------------------------------------------------------------- #
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            contact_email TEXT,
            description TEXT,
            last_review_date TEXT NOT NULL,
            answers TEXT NOT NULL,
            risk_score REAL NOT NULL,
            tier TEXT NOT NULL,
            review_due_date TEXT NOT NULL,
            created TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def create_vendor(name, category, contact_email, description, answers,
                  last_review_date=None):
    last_review_date = last_review_date or date.today().isoformat()
    risk, tier = score_answers(answers)
    due = review_due(last_review_date, tier)
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO vendors
           (name, category, contact_email, description, last_review_date,
            answers, risk_score, tier, review_due_date, created)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (name, category, contact_email, description, last_review_date,
         json.dumps(answers), risk, tier, due, date.today().isoformat()))
    conn.commit()
    vid = cur.lastrowid
    conn.close()
    return vid


def update_vendor(vid, name, category, contact_email, description, answers,
                  last_review_date):
    risk, tier = score_answers(answers)
    due = review_due(last_review_date, tier)
    conn = get_conn()
    conn.execute(
        """UPDATE vendors SET name=?, category=?, contact_email=?, description=?,
           last_review_date=?, answers=?, risk_score=?, tier=?, review_due_date=?
           WHERE id=?""",
        (name, category, contact_email, description, last_review_date,
         json.dumps(answers), risk, tier, due, vid))
    conn.commit()
    conn.close()


def delete_vendor(vid):
    conn = get_conn()
    conn.execute("DELETE FROM vendors WHERE id=?", (vid,))
    conn.commit()
    conn.close()


def _row_to_dict(row):
    d = dict(row)
    d["answers"] = json.loads(d["answers"])
    return d


def get_vendor(vid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM vendors WHERE id=?", (vid,)).fetchone()
    conn.close()
    return _row_to_dict(row) if row else None


def list_vendors():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM vendors ORDER BY risk_score DESC").fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def portfolio_stats():
    vendors = list_vendors()
    today = date.today().isoformat()
    stats = {
        "total": len(vendors),
        "by_tier": {t: 0 for t in ("Critical", "High", "Medium", "Low")},
        "overdue": 0,
        "avg_score": 0.0,
    }
    for v in vendors:
        stats["by_tier"][v["tier"]] += 1
        if v["review_due_date"] < today:
            stats["overdue"] += 1
    if vendors:
        stats["avg_score"] = round(
            sum(v["risk_score"] for v in vendors) / len(vendors), 1)
    return stats
