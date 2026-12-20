"""Generate a source-attributed shortlist from live OSM data; verification is a human task.
Run: python -m backend.scripts.export_organizations 16.989 82.247 50000
"""
import csv,sys
from pathlib import Path
from backend.services.organization_service import find_nearby_organizations

def main():
    if len(sys.argv) not in (3,4):raise SystemExit('Usage: python -m backend.scripts.export_organizations LAT LON [RADIUS_METRES]')
    lat,lon=map(float,sys.argv[1:3]); radius=int(sys.argv[3]) if len(sys.argv)>3 else 50000
    results=find_nearby_organizations(lat,lon,'all',radius)
    path=Path('evidence/organizations_osm_candidates.csv');path.parent.mkdir(exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        fields=['name','type','latitude','longitude','address','distance_km','source_url','source','team_verified','accepts_category','contact_confirmation']
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in results:w.writerow({**r,'team_verified':'NO','accepts_category':'UNCONFIRMED','contact_confirmation':'NOT CONTACTED'})
    print(f'Exported {len(results)} genuine OSM candidates with source links to {path}.')
    if len(results)<30:print('Fewer than 30 at this radius. Change area/radius, and verify 30 candidates manually.')
    else:print('These are candidates, NOT curated/verified partner acceptances. The team must verify at least 30.')
if __name__=='__main__':main()
