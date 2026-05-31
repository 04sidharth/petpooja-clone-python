from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from ..models import db, Lead, LeadStatus, Task, TaskPriority, TaskStatus
import uuid

leads_bp = Blueprint("leads", __name__, url_prefix="/leads")

STAGES = [
    {"status": "NEW",       "label": "New Leads",  "emoji": "🆕", "color": "#3b82f6"},
    {"status": "CONTACTED", "label": "Contacted",  "emoji": "📞", "color": "#7c3aed"},
    {"status": "QUALIFIED", "label": "Qualified",  "emoji": "✅", "color": "#4f46e5"},
    {"status": "PROPOSAL",  "label": "Proposal",   "emoji": "📋", "color": "#f59e0b"},
    {"status": "WON",       "label": "Won",         "emoji": "🏆", "color": "#059669"},
    {"status": "LOST",      "label": "Lost",        "emoji": "❌", "color": "#ef4444"},
]

@leads_bp.route("/")
@login_required
def index():
    rid   = current_user.restaurant_id
    leads = Lead.query.filter_by(restaurant_id=rid)\
        .order_by(Lead.created_at.desc()).all()

    # Group by status
    pipeline = {s["status"]: [] for s in STAGES}
    total_value = 0
    won_value   = 0
    for lead in leads:
        pipeline[lead.status.value].append(lead)
        total_value += float(lead.value or 0)
        if lead.status == LeadStatus.WON:
            won_value += float(lead.value or 0)

    win_rate = round(len(pipeline["WON"]) / len(leads) * 100) if leads else 0

    return render_template("leads/index.html",
        stages=STAGES, pipeline=pipeline,
        total_value=total_value, won_value=won_value,
        total_leads=len(leads), win_rate=win_rate,
    )

@leads_bp.route("/new", methods=["POST"])
@login_required
def new_lead():
    f = request.form
    lead = Lead(
        id=uuid.uuid4().hex,
        restaurant_id=current_user.restaurant_id,
        created_by_id=current_user.id,
        name=f.get("name","").strip(),
        phone=f.get("phone","").strip() or None,
        email=f.get("email","").strip() or None,
        company=f.get("company","").strip() or None,
        status=LeadStatus[f.get("status","NEW")],
        source=f.get("source","OTHER"),
        value=float(f.get("value",0) or 0),
        notes=f.get("notes","").strip() or None,
    )
    db.session.add(lead); db.session.commit()
    flash(f"Lead '{lead.name}' created.", "success")
    return redirect(url_for("leads.index"))

@leads_bp.route("/<lead_id>/move", methods=["POST"])
@login_required
def move_lead(lead_id):
    lead = Lead.query.filter_by(id=lead_id, restaurant_id=current_user.restaurant_id).first_or_404()
    new_status = request.form.get("status")
    try:
        lead.status = LeadStatus[new_status]
        db.session.commit()
    except KeyError:
        pass
    return redirect(url_for("leads.index"))

@leads_bp.route("/tasks")
@login_required
def tasks():
    rid   = current_user.restaurant_id
    tasks = Task.query.filter_by(restaurant_id=rid)\
        .order_by(Task.due_date.asc().nulls_last(), Task.created_at.desc()).all()
    overdue = sum(1 for t in tasks if t.is_overdue)
    return render_template("leads/tasks.html", tasks=tasks,
        overdue=overdue, priorities=[p.value for p in TaskPriority])

@leads_bp.route("/tasks/new", methods=["POST"])
@login_required
def new_task():
    f = request.form
    from datetime import datetime
    due_date = None
    if f.get("due_date"):
        try: due_date = datetime.strptime(f.get("due_date"), "%Y-%m-%d")
        except ValueError: pass
    task = Task(
        id=uuid.uuid4().hex,
        restaurant_id=current_user.restaurant_id,
        created_by_id=current_user.id,
        title=f.get("title","").strip(),
        description=f.get("description","").strip() or None,
        due_date=due_date,
        priority=TaskPriority[f.get("priority","MEDIUM")],
    )
    db.session.add(task); db.session.commit()
    flash("Task created.", "success")
    return redirect(url_for("leads.tasks"))

@leads_bp.route("/tasks/<task_id>/done", methods=["POST"])
@login_required
def complete_task(task_id):
    task = Task.query.filter_by(id=task_id, restaurant_id=current_user.restaurant_id).first_or_404()
    task.status = TaskStatus.DONE if task.status != TaskStatus.DONE else TaskStatus.PENDING
    db.session.commit()
    return redirect(url_for("leads.tasks"))
