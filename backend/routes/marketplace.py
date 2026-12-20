"""Sandbox resale marketplace with in-app enquiries; no real-money payments."""
import json
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import BaseModel,Field
from backend.db import connection,log_action
from backend.security import current_user,require_role
from backend.services.phase2_recommender import CATEGORIES
router=APIRouter(prefix='/api/marketplace',tags=['Resale Marketplace'])

class ListingCreate(BaseModel):
    title:str=Field(min_length=2,max_length=120)
    category:str
    condition:Literal['excellent','good','fair']
    price:float=Field(ge=0,le=1_000_000)
    description:str=Field(min_length=5,max_length=1500)
    specs:dict[str,str]=Field(default_factory=dict,max_length=30)
    general_area:str=Field(min_length=2,max_length=120)
    image_url:str | None=None

@router.post('/listings',status_code=201)
def add_listing(data:ListingCreate,user=Depends(require_role('user','admin'))):
    if data.category not in CATEGORIES:raise HTTPException(422,'Invalid category.')
    if any(len(k)>60 or len(v)>200 for k,v in data.specs.items()):raise HTTPException(422,'Listing specifications are too long.')
    if data.image_url and (not data.image_url.startswith('/uploads/') or '..' in data.image_url):
        raise HTTPException(422,'Invalid uploaded photo URL.')
    with connection() as db:
        cur=db.execute('''INSERT INTO listings(owner_id,title,category,condition,price,description,specs_json,general_area,image_url)
            VALUES(?,?,?,?,?,?,?,?,?)''',(user['id'],data.title,data.category,data.condition,data.price,data.description,json.dumps(data.specs),data.general_area,data.image_url))
        log_action(db,user['id'],'create_resale_listing',f'listing:{cur.lastrowid}')
        return {'id':cur.lastrowid,'message':'Sandbox listing published. No payment service is connected.'}

@router.get('/listings')
def get_listings(q:str='',category:str='All'):
    with connection() as db:
        items=db.execute('''SELECT l.id,l.title,l.category,l.condition,l.price,l.description,l.specs_json,l.general_area,l.image_url,l.status,l.created_at,u.name AS seller
            FROM listings l JOIN users u ON l.owner_id=u.id WHERE l.status='available' ORDER BY l.id DESC LIMIT 100''').fetchall()
    return {'listings':[{**dict(r),'specs':json.loads(r['specs_json'])} for r in items
      if (category=='All' or r['category']==category) and (not q or q.lower() in (r['title']+' '+r['description']).lower())]}

@router.get('/mine')
def mine(user=Depends(current_user)):
    with connection() as db:
        rows=db.execute('SELECT * FROM listings WHERE owner_id=? ORDER BY id DESC',(user['id'],)).fetchall()
    return {'listings':[{**dict(r),'specs':json.loads(r['specs_json'])} for r in rows]}

class Enquiry(BaseModel):
    message:str=Field(min_length=5,max_length=500)

@router.post('/listings/{listing_id}/interest',status_code=201)
def interest(listing_id:int,data:Enquiry,user=Depends(require_role('user','admin'))):
    with connection() as db:
        listing=db.execute('SELECT * FROM listings WHERE id=?',(listing_id,)).fetchone()
        if not listing or listing['status']!='available':raise HTTPException(404,'Listing unavailable.')
        if listing['owner_id']==user['id']:raise HTTPException(400,'You cannot enquire about your own listing.')
        cur=db.execute('INSERT INTO inquiries(listing_id,buyer_id,message) VALUES(?,?,?)',(listing_id,user['id'],data.message))
        log_action(db,user['id'],'send_resale_enquiry',f'listing:{listing_id}')
        return {'id':cur.lastrowid,'message':'Your in-app enquiry was recorded for the seller.'}

@router.get('/inquiries')
def inquiries(user=Depends(current_user)):
    with connection() as db:
        rows=db.execute('''SELECT i.id,i.message,i.created_at,l.title,u.name AS buyer
            FROM inquiries i JOIN listings l ON l.id=i.listing_id JOIN users u ON u.id=i.buyer_id
            WHERE l.owner_id=? ORDER BY i.id DESC''',(user['id'],)).fetchall()
    return {'inquiries':[dict(r) for r in rows]}

@router.patch('/listings/{listing_id}/close')
def close(listing_id:int,user=Depends(current_user)):
    with connection() as db:
        row=db.execute('SELECT * FROM listings WHERE id=?',(listing_id,)).fetchone()
        if not row:raise HTTPException(404,'Listing not found.')
        if row['owner_id']!=user['id'] and user['role']!='admin':raise HTTPException(403,'Not your listing.')
        db.execute('UPDATE listings SET status=? WHERE id=?',('closed',listing_id))
        log_action(db,user['id'],'close_resale_listing',f'listing:{listing_id}')
        return {'message':'Listing closed.'}
