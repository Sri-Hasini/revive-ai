"""Pickup flow. Real OSM POIs are discovery-only; only fictional demo partner may accept.
The receipt is generated after an actual in-app demo completion event.
"""
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from typing import Literal
from fastapi.responses import StreamingResponse
from backend.db import connection,log_action
from backend.security import current_user,require_role
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from io import BytesIO
from datetime import datetime,timezone
router=APIRouter(prefix='/api/pickups',tags=['R2 Pickup & Receipt'])

class PickupCreate(BaseModel):
    item_name:str=Field(min_length=2,max_length=100)
    category:str=Field(min_length=2,max_length=60)
    action:Literal['DONATE','REPAIR','RECYCLE']
    organization_name:str=Field(min_length=2,max_length=150)
    organization_source:str | None=None
    area:str=Field(min_length=2,max_length=120)
    demo_partner:bool=False
    note:str=Field(default='',max_length=300)

class StatusUpdate(BaseModel):
    status:Literal['accepted','completed','rejected']

@router.post('',status_code=201)
def request_pickup(data:PickupCreate,user=Depends(require_role('user','admin'))):
    with connection() as db:
        org=None
        if data.demo_partner:
            org=db.execute("SELECT id FROM users WHERE role='organisation' AND email='partner@example.com'").fetchone()
            if org is None:raise HTTPException(409,'Demo partner missing. Run python -m backend.seed_demo to create sandbox accounts.')
        cur=db.execute('''INSERT INTO pickups(user_id,organisation_user_id,item_name,category,action,organization_name,organization_source,area,note)
            VALUES(?,?,?,?,?,?,?,?,?)''',(user['id'],org['id'] if org else None,data.item_name,data.category,data.action,
                  'Demo Partner (simulated)' if data.demo_partner else data.organization_name,
                  None if data.demo_partner else data.organization_source,data.area,data.note))
        log_action(db,user['id'],'request_pickup',f'pickup:{cur.lastrowid}')
        return {'id':cur.lastrowid,'status':'requested','simulated_partner':bool(data.demo_partner),'note':
            'Pickup is visible to the sandbox partner account.' if org else 'Request saved only in ReVive AI; not transmitted to this real-world organization.'}

@router.get('/mine')
def mine(user=Depends(current_user)):
    with connection() as db:
        rows=db.execute('''SELECT id,item_name,category,action,organization_name,organization_source,status,area,requested_at,accepted_at,completed_at,note FROM pickups WHERE user_id=? ORDER BY id DESC''',(user['id'],)).fetchall()
    return {'pickups':[dict(r) for r in rows]}

@router.get('/inbox')
def inbox(user=Depends(require_role('organisation','admin'))):
    with connection() as db:
        rows=db.execute('''SELECT id,item_name,category,action,organization_name,status,area,requested_at,accepted_at,completed_at FROM pickups WHERE organisation_user_id=? ORDER BY id DESC''' if user['role']=='organisation' else '''SELECT id,item_name,category,action,organization_name,status,area,requested_at,accepted_at,completed_at FROM pickups ORDER BY id DESC''',
                        (user['id'],) if user['role']=='organisation' else ()).fetchall()
    return {'pickups':[dict(r) for r in rows]}

@router.patch('/{pickup_id}/status')
def change_status(pickup_id:int,update:StatusUpdate,user=Depends(require_role('organisation','admin'))):
    with connection() as db:
        row=db.execute('SELECT * FROM pickups WHERE id=?',(pickup_id,)).fetchone()
        if not row:raise HTTPException(404,'Pickup not found.')
        if user['role']!='admin' and row['organisation_user_id']!=user['id']:raise HTTPException(403,'Not assigned to your organization.')
        if not row['organisation_user_id']:raise HTTPException(403,'External organizations have not joined this sandbox and cannot accept here.')
        if update.status in ('accepted','rejected') and row['status']!='requested':raise HTTPException(409,'Only requested pickups may be accepted or rejected.')
        if update.status=='completed' and row['status']!='accepted':raise HTTPException(409,'Accept the pickup before completing it.')
        col='accepted_at' if update.status=='accepted' else 'completed_at' if update.status=='completed' else None
        if col:
            db.execute(f'UPDATE pickups SET status=?, {col}=? WHERE id=?',(update.status,datetime.now(timezone.utc).isoformat(),pickup_id))
        else:db.execute('UPDATE pickups SET status=? WHERE id=?',(update.status,pickup_id))
        log_action(db,user['id'],'update_pickup',f'pickup:{pickup_id}:{update.status}')
        return {'id':pickup_id,'status':update.status,'receipt_available':update.status=='completed' and row['action']=='DONATE'}

@router.get('/{pickup_id}/receipt')
def receipt(pickup_id:int,user=Depends(current_user)):
    with connection() as db:
        row=db.execute('''SELECT p.*,u.name AS donor FROM pickups p JOIN users u ON u.id=p.user_id WHERE p.id=?''',(pickup_id,)).fetchone()
    if not row:raise HTTPException(404,'Pickup not found.')
    if user['id'] not in (row['user_id'],row['organisation_user_id']) and user['role']!='admin':raise HTTPException(403,'Receipt belongs to another user.')
    if row['status']!='completed' or row['action']!='DONATE':raise HTTPException(409,'Donation receipt is only available after a completed donation.')
    f=BytesIO();c=canvas.Canvas(f,pagesize=A4);w,h=A4
    c.setFillColor(colors.HexColor('#188851'));c.rect(0,h-128,w,128,fill=1,stroke=0)
    c.setFillColor(colors.white);c.setFont('Helvetica-Bold',22);c.drawString(45,h-65,'ReVive AI - Donation Receipt')
    c.setFont('Helvetica',10);c.drawString(45,h-90,'Sandbox proof of completed in-app donation; not a tax receipt')
    c.setFillColor(colors.HexColor('#213d2d'));c.setFont('Helvetica-Bold',12)
    details=[('Receipt reference',f'RV-{pickup_id:06d}'),('Donor',row['donor']),('Item',row['item_name']),('Category',row['category']),('Partner',row['organization_name']),('Location',row['area']),('Completion time',row['completed_at'] or 'N/A'),('Status','COMPLETED (sandbox)')]
    yy=h-175
    for label,value in details:
        c.setFont('Helvetica-Bold',10);c.drawString(45,yy,label+':')
        c.setFont('Helvetica',10);c.drawString(185,yy,str(value)[:70]); yy-=30
    c.setFillColor(colors.HexColor('#65766c'));c.setFont('Helvetica',9);c.drawString(45,70,'Created by ReVive AI for simulated hackathon transaction evidence.');c.save();f.seek(0)
    return StreamingResponse(f,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="revive-donation-{pickup_id}.pdf"'})
