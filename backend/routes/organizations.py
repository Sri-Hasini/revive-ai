from fastapi import APIRouter,HTTPException,Query
from backend.services.organization_service import find_nearby_organizations
router=APIRouter()
@router.get('/organizations/nearby')
def nearby(lat:float=Query(...,ge=-90,le=90),lon:float=Query(...,ge=-180,le=180),
           type:str=Query('all'),radius:int=Query(10000,ge=500,le=100000),category:str=''):
    if type not in ('all','repair','donate','recycle','e_waste'):raise HTTPException(422,'Invalid organization type.')
    try:
        results=find_nearby_organizations(lat,lon,type,radius,category)
    except RuntimeError as exc:raise HTTPException(502,str(exc))
    return {'count':len(results),'organizations':results,'coverage_note':
      'Live OSM data, not a verified partner network. Check organization suitability independently. The map can contain fewer than 30 locations in some areas.'}
