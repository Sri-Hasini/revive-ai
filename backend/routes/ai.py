from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from backend.services.vision import identify_item
from backend.services.media import validate_image
router=APIRouter(prefix='/api/ai',tags=['AI Photo Identification'])
@router.post('/analyze')
async def analyze_image(file:UploadFile=File(...),category:str=Form('Other'),mode:str=Form('single'),language:str=Form('en')):
    if language not in ('en','te','hi'): raise HTTPException(422,'Unsupported language.')
    if mode not in ('single','group'): raise HTTPException(422,'mode must be single or group')
    if category not in ('Electronics','Furniture','Clothing','Books','Plastic','Glass','Metal','Paper','Home Essentials','Other'):
        raise HTTPException(422,'Select a supported category.')
    data=await file.read(5*1024*1024+1)
    validate_image(data,file.content_type)
    try:
        return identify_item(data,file.content_type,selected_category=category,image_mode=mode,language=language)
    except RuntimeError as exc:
        status=503 if 'GEMINI_API_KEY' in str(exc) else 502
        raise HTTPException(status,str(exc)) from exc
    finally: await file.close()
