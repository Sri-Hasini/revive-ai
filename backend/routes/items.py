from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from typing import Literal
import json
from backend.db import connection,log_action
from backend.security import current_user,require_role
from backend.services.phase2_recommender import CATEGORIES,ACTIONS
router=APIRouter(prefix='/api/items',tags=['Item Tracking'])
class NewItem(BaseModel):
 name:str=Field(min_length=2,max_length=120)
 category:str
 condition:str='unknown'
 image_url:str | None=None
 mode:Literal['single','group']='single'
 selected_action:str
 reason:str=Field(default='',max_length=600)
 answers:dict[str,str]={}
@router.post('',status_code=201)
def save(item:NewItem,user=Depends(require_role('user','admin'))):
 if item.category not in CATEGORIES or item.selected_action not in ACTIONS:raise HTTPException(422,'Invalid category or action.')
 with connection() as db:
  cur=db.execute('''INSERT INTO items(owner_id,name,category,condition,image_url,mode,selected_action,reason,answers_json)
             VALUES(?,?,?,?,?,?,?,?,?)''',(user['id'],item.name,item.category,item.condition,item.image_url,item.mode,item.selected_action,item.reason,json.dumps(item.answers)))
  log_action(db,user['id'],'save_item',f'item:{cur.lastrowid}')
  return {'id':cur.lastrowid,'message':'Item saved to account.'}
@router.get('/mine')
def mine(user=Depends(current_user)):
 with connection() as db:
  rows=db.execute('SELECT id,name,category,condition,image_url,mode,selected_action,reason,created_at FROM items WHERE owner_id=? ORDER BY id DESC',(user['id'],)).fetchall()
 return {'items':[dict(r) for r in rows]}
