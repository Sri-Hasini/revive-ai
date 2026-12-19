from fastapi import APIRouter
from pydantic import BaseModel,Field
from typing import Literal
from backend.services.phase2_recommender import CATEGORIES,QUESTIONS,evaluate
router=APIRouter(prefix='/api/decisions', tags=['R1 Recommendations'])

class DecisionRequest(BaseModel):
    item_name:str=Field(min_length=2,max_length=120)
    category:str
    condition:Literal['excellent','good','fair','poor','unknown']='unknown'
    answers:dict[str,str]={}
    desired_action:str | None=None
    optional_notes:str=Field(default='',max_length=500)

@router.get('/categories')
def get_categories():return {'categories':CATEGORIES,'questions':QUESTIONS,'actions':['REUSE','REPAIR','DONATE','RECYCLE','RESALE']}

@router.post('/recommend')
def recommend(item:DecisionRequest):
    missing=[q['label'] for q in QUESTIONS.get(item.category,[]) if q['required'] and item.answers.get(q['key']) not in q['options']]
    if missing:
        from fastapi import HTTPException
        raise HTTPException(422,detail='Mandatory questionnaire: '+', '.join(missing))
    return evaluate(item.item_name,item.category,item.condition,item.answers,item.desired_action,item.optional_notes)
