from fastapi import APIRouter,UploadFile,File,Depends
from backend.db import connection,log_action
from backend.security import require_role
from backend.services.media import validate_image,save_image,MAX_BYTES
router=APIRouter(prefix='/api/media',tags=['Media'])
@router.post('/upload')
async def upload(file:UploadFile=File(...),user=Depends(require_role('user','admin'))):
    content=await file.read(MAX_BYTES+1)
    validate_image(content,file.content_type)
    path=save_image(content,file.content_type)
    with connection() as db:
        log_action(db,user['id'],'upload_item_image','media_upload')
    return {'url':path,'message':'Photo saved for your listing.'}
