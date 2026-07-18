#!/usr/bin/env python3
"""
app.py - Flask web front end for the Vendor / Third-Party Risk (TPRM) tracker.

Routes:
    /                       dashboard (portfolio stats + vendor table)
    /vendor/new             add a vendor (questionnaire form)
    /vendor/<id>            vendor detail + questionnaire answers
    /vendor/<id>/edit       edit a vendor
    /vendor/<id>/delete     delete a vendor (POST)

Run:
    python seed.py     # once, to create tprm.db with 3 sample vendors
    python app.py      # then open http://127.0.0.1:5000
"""

from flask import (Flask, redirect, render_template, request, url_for, abort)

import tprm

app = Flask(__name__)


@app.before_request
def _ensure_db():
    tprm.init_db()


def _parse_answers(form):
    answers = {}
    for q in tprm.QUESTIONNAIRE:
        answers[q["id"]] = int(form.get(q["id"], 0))
    return answers


@app.route("/")
def dashboard():
    vendors = tprm.list_vendors()
    stats = tprm.portfolio_stats()
    from datetime import date
    return render_template("dashboard.html", vendors=vendors, stats=stats,
                           today=date.today().isoformat())


@app.route("/vendor/new", methods=["GET", "POST"])
def new_vendor():
    if request.method == "POST":
        answers = _parse_answers(request.form)
        vid = tprm.create_vendor(
            request.form["name"],
            request.form.get("category", ""),
            request.form.get("contact_email", ""),
            request.form.get("description", ""),
            answers,
            request.form.get("last_review_date") or None,
        )
        return redirect(url_for("vendor_detail", vid=vid))
    return render_template("vendor_form.html", questionnaire=tprm.QUESTIONNAIRE,
                           vendor=None, action=url_for("new_vendor"))


@app.route("/vendor/<int:vid>")
def vendor_detail(vid):
    vendor = tprm.get_vendor(vid)
    if not vendor:
        abort(404)
    # Attach human labels for each answer.
    answer_view = []
    for q in tprm.QUESTIONNAIRE:
        val = vendor["answers"].get(q["id"], 0)
        label = next((lbl for lbl, v in q["options"] if v == val), str(val))
        answer_view.append({"text": q["text"], "label": label,
                            "value": val, "weight": q["weight"]})
    return render_template("vendor_detail.html", vendor=vendor,
                           answer_view=answer_view)


@app.route("/vendor/<int:vid>/edit", methods=["GET", "POST"])
def edit_vendor(vid):
    vendor = tprm.get_vendor(vid)
    if not vendor:
        abort(404)
    if request.method == "POST":
        answers = _parse_answers(request.form)
        tprm.update_vendor(
            vid,
            request.form["name"],
            request.form.get("category", ""),
            request.form.get("contact_email", ""),
            request.form.get("description", ""),
            answers,
            request.form.get("last_review_date") or vendor["last_review_date"],
        )
        return redirect(url_for("vendor_detail", vid=vid))
    return render_template("vendor_form.html", questionnaire=tprm.QUESTIONNAIRE,
                           vendor=vendor, action=url_for("edit_vendor", vid=vid))


@app.route("/vendor/<int:vid>/delete", methods=["POST"])
def remove_vendor(vid):
    tprm.delete_vendor(vid)
    return redirect(url_for("dashboard"))


@app.template_filter("tier_class")
def tier_class(tier):
    return {"Critical": "crit", "High": "high",
            "Medium": "med", "Low": "low"}.get(tier, "low")


if __name__ == "__main__":
    tprm.init_db()
    app.run(debug=True)
