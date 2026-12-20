from fastapi import APIRouter,HTTPException,Query
from backend.services.organization_service import find_nearby_with_status
router=APIRouter()
@router.get('/organizations/nearby')
def nearby(lat:float=Query(...,ge=-90,le=90),lon:float=Query(...,ge=-180,le=180),
           type:str=Query('all'),radius:int=Query(10000,ge=500,le=100000),category:str=''):
    if type not in ('all','repair','donate','recycle','e_waste'):raise HTTPException(422,'Invalid organization type.')
    try:
        return find_nearby_with_status(lat,lon,type,radius,category)
    except ValueError as exc:
        raise HTTPException(422,str(exc))

@router.get("/organizations/config")
def locations_configuration():
    import os, json
    from pathlib import Path
    from backend.services.organization_service import CURATED_FILE
    try:
        verified_count = len(json.loads(Path(CURATED_FILE).read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        verified_count = 0
    return {"geoapify_configured": bool(os.environ.get("GEOAPIFY_API_KEY", "").strip()),
            "live_places_require_internet": True, "curated_location_count": verified_count,
            "note": "Returned businesses are candidates; call them to verify item acceptance."}
