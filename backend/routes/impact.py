"""R3: household impact, one reward per completed record, public-safe ranks."""
from datetime import datetime, timezone, timedelta
from io import BytesIO
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from backend.db import connection, log_action
from backend.security import require_role
from backend.services.impact import POINTS, MATERIALS, BY_CATEGORY, WARM_URL, TEXTILE_URL, options, estimate, badge

router = APIRouter(prefix="/api/impact", tags=["R3 Impact and Rewards"])
household = require_role("user")
IST = timezone(timedelta(hours=5, minutes=30))

# Only a confirmed REUSE record or a partner-completed pickup is counted.
EVENTS = """
SELECT 'item' AS source,i.id AS source_id,i.owner_id AS user_id,i.name AS item_name,
 i.category,'REUSE' AS action,d.recorded_at AS completed_at,d.weight_kg,d.material,d.co2_kg,d.factor
 FROM items i JOIN impact_details d ON d.source='item' AND d.source_id=i.id AND d.user_id=i.owner_id
 WHERE i.selected_action='REUSE'
UNION ALL
SELECT 'pickup',p.id,p.user_id,p.item_name,p.category,p.action,p.completed_at,
 d.weight_kg,d.material,d.co2_kg,d.factor
 FROM pickups p LEFT JOIN impact_details d ON d.source='pickup' AND d.source_id=p.id AND d.user_id=p.user_id
 WHERE p.status='completed' AND p.action IN ('DONATE','REPAIR','RECYCLE')
"""

def events(db, user_id=None):
    sql = f"SELECT * FROM ({EVENTS})"
    args = ()
    if user_id is not None:
        sql += " WHERE user_id=?"
        args = (user_id,)
    rows = [dict(r) for r in db.execute(sql + " ORDER BY completed_at DESC,source_id DESC", args)]
    for row in rows:
        row["points"] = POINTS[row["action"]]
    return rows

def month_key(timestamp):
    if not timestamp:
        return ""
    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).strftime("%Y-%m")

def valid_month(month):
    if month is None:
        return datetime.now(IST).strftime("%Y-%m")
    try:
        dt = datetime.strptime(month, "%Y-%m")
        if dt.strftime("%Y-%m") != month:
            raise ValueError()
    except ValueError:
        raise HTTPException(422, "Month must be YYYY-MM.")
    return month

def summary(rows):
    return {
        "completed": len(rows),
        "points": sum(r["points"] for r in rows),
        "waste_kg": round(sum(r["weight_kg"] or 0 for r in rows), 3),
        "co2_kg": round(sum(r["co2_kg"] or 0 for r in rows), 3),
        "missing_weight": sum(r["weight_kg"] is None for r in rows),
        "missing_co2": sum(r["co2_kg"] is None for r in rows),
        "by_action": {action: sum(r["action"] == action for r in rows) for action in POINTS}
    }

class RecordImpact(BaseModel):
    source: Literal["item", "pickup"]
    source_id: int = Field(gt=0)
    weight_kg: float = Field(ge=0.001, le=1000, allow_inf_nan=False)
    material: str = Field(min_length=1, max_length=80)
    confirmed: Literal[True]

@router.get("/mine")
def my_impact(month: str | None = Query(None), user=Depends(household)):
    month = valid_month(month)
    with connection() as db:
        rows = events(db, user["id"])
        pending = [dict(r) for r in db.execute("""
            SELECT 'item' AS source,i.id AS source_id,i.name AS item_name,i.category,'REUSE' AS action
            FROM items i WHERE owner_id=? AND selected_action='REUSE'
             AND NOT EXISTS (SELECT 1 FROM impact_details d WHERE d.source='item' AND d.source_id=i.id)
            ORDER BY i.id DESC
        """, (user["id"],))]
    # Completed pickup points count immediately. Weight can be recorded later.
    pending += [r for r in rows if r["source"] == "pickup" and r["weight_kg"] is None]
    selected = [r for r in rows if month_key(r["completed_at"]) == month]
    total = summary(rows)
    return {"lifetime":total,"monthly":summary(selected),"month":month,"history":selected,
            "pending":pending,"badge":badge(total["points"]), "materials":MATERIALS,
            "materials_by_category":{k: options(k) for k in BY_CATEGORY},
            "sources":[WARM_URL,TEXTILE_URL]}

@router.post("/record", status_code=201)
def record_impact(data: RecordImpact, user=Depends(household)):
    with connection() as db:
        # Lock before checking so two concurrent submissions cannot double count.
        db.execute("BEGIN IMMEDIATE")
        if data.source == "item":
            row = db.execute("SELECT owner_id AS user_id,name AS item_name,category,selected_action AS action FROM items WHERE id=?", (data.source_id,)).fetchone()
        else:
            row = db.execute("SELECT user_id,item_name,category,action,status FROM pickups WHERE id=?", (data.source_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Item or pickup not found.")
        if row["user_id"] != user["id"]:
            raise HTTPException(403, "This record belongs to another user.")
        if data.source == "item" and row["action"] != "REUSE":
            raise HTTPException(409, "Only saved reuse items can be confirmed here.")
        if data.source == "pickup" and (row["status"] != "completed" or row["action"] not in ("DONATE","REPAIR","RECYCLE")):
            raise HTTPException(409, "Organization must complete this pickup first.")
        if data.material not in options(row["category"]):
            raise HTTPException(422, "Select a supported material for this category.")
        if db.execute("SELECT 1 FROM impact_details WHERE source=? AND source_id=?", (data.source,data.source_id)).fetchone():
            raise HTTPException(409, "Impact has already been recorded for this action.")
        co2, f = estimate(data.material, row["action"], data.weight_kg)
        db.execute("""INSERT INTO impact_details(source,source_id,user_id,weight_kg,material,co2_kg,factor)
            VALUES(?,?,?,?,?,?,?)""",(data.source,data.source_id,user["id"],data.weight_kg,data.material,co2,f))
        log_action(db,user["id"],"record_impact",f"{data.source}:{data.source_id}")
        return {"message":"Impact recorded.", "points":POINTS[row["action"]],
                "co2_kg":co2,"waste_kg":data.weight_kg,"factor":f}

@router.get("/leaderboard")
def leaderboard(user=Depends(household)):
    with connection() as db:
        rows = events(db)
        members = {r["id"] for r in db.execute("SELECT id FROM users WHERE role='user'")}
    scores = {}
    for row in rows:
        uid=row["user_id"]
        if uid in members:
            scores[uid] = scores.get(uid,0)+row["points"]
    ordered=sorted(scores.items(),key=lambda x:(-x[1],x[0]))
    return {"leaders":[{"rank":i+1,"name":"You" if uid==user["id"] else f"Eco Member #{uid}",
        "points":score,"badge":badge(score),"is_you":uid==user["id"]} for i,(uid,score) in enumerate(ordered[:20])],
        "your_rank":next((i+1 for i,(uid,_) in enumerate(ordered) if uid==user["id"]),None)}

@router.get("/report")
def report(month: str | None = Query(None), user=Depends(household)):
    month=valid_month(month)
    with connection() as db:
        rows=[r for r in events(db,user["id"]) if month_key(r["completed_at"])==month]
    totals=summary(rows); out=BytesIO(); c=canvas.Canvas(out,pagesize=A4)
    w,h=A4
    def header():
        c.setFillColorRGB(.10,.43,.27);c.rect(0,h-90,w,90,fill=1,stroke=0)
        c.setFillColorRGB(1,1,1);c.setFont("Helvetica-Bold",21)
        c.drawString(40,h-42,"ReVive AI | Monthly impact")
        c.setFont("Helvetica",12);c.drawString(40,h-65,f"Member #{user['id']}  |  {month} (IST)")
        c.setFillColorRGB(.1,.22,.15);c.setFont("Helvetica",11)
    header(); y=h-120
    for line in [f"Completed actions: {totals['completed']}",f"Reward points: {totals['points']}",
                 f"Estimated CO2e avoided: {totals['co2_kg']:.3f} kg (known estimates only)",
                 f"Estimated waste diverted: {totals['waste_kg']:.3f} kg (known weights only)",
                 f"Missing carbon estimates: {totals['missing_co2']}"]:
        c.drawString(40,y,line);y-=21
    y-=10
    c.drawString(40,y,"Item | Action | Weight (kg) | CO2e (kg) | Points");y-=20
    for row in rows:
        if y<78:
            c.showPage();header();y=h-120
        weight="-" if row["weight_kg"] is None else f"{row['weight_kg']:.3f}"
        co2="-" if row["co2_kg"] is None else f"{row['co2_kg']:.3f}"
        name=row["item_name"].encode("latin-1","replace").decode("latin-1")[:39]
        c.drawString(40,y,f"{name} | {row['action']} | {weight} | {co2} | {row['points']}")
        y-=20
    if y<90:
        c.showPage();header();y=h-120
    c.setFont("Helvetica",9)
    c.drawString(40,y-10,"Scenario estimates, not verified offsets. Sources: EPA WARM v16 and WRAP.")
    c.drawString(40,y-25,"Self-reported reuse and simulated partner completions; no real money.")
    c.drawString(40,y-40,"Methodology: R3_IMPACT_METHOD.md in the repository.")
    c.save();out.seek(0)
    return StreamingResponse(out,media_type="application/pdf",headers={"Content-Disposition":f'attachment; filename="revive-impact-{month}.pdf"'})
