"""Discover genuine OpenStreetMap POIs and preserve source attribution.
No synthetic NGO/shop addresses are inserted into the live lookup results.
OSM tags indicate potential suitability; phone ahead to verify acceptance.
"""
import requests,math
OVERPASS_URLS=['https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter','https://overpass-api.de/api/interpreter']
TAGS={
 'repair':['["shop"="repair"]','["craft"="electronics_repair"]','["shop"="computer"]["service:repair"="yes"]','["shop"="mobile_phone"]["service:repair"="yes"]','["shop"="bicycle"]["service:bicycle:repair"="yes"]'],
 'donate':['["shop"="charity"]','["amenity"="charity"]','["social_facility"="outreach"]'],
 'recycle':['["amenity"="recycling"]','["shop"="recycling"]'],
 'e_waste':['["amenity"="recycling"]["recycling:electrical_appliances"="yes"]', '["amenity"="recycling"]["recycling:small_appliances"="yes"]','["amenity"="recycling"]["recycling:computers"="yes"]'],
}
def haversine(lat,lon,a,b):
    radius=6371
    p1,p2=math.radians(lat),math.radians(a)
    dp=p2-p1;dl=math.radians(b-lon)
    t=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return round(2*radius*math.asin(min(1,math.sqrt(t))),2)

def find_nearby_organizations(lat,lon,organization_type='all',radius=10000,category=None):
    if not -90<=lat<=90 or not -180<=lon<=180:raise ValueError('Invalid coordinates.')
    if not 500<=radius<=100000:raise ValueError('Radius must be between 500 and 100000 metres.')
    if organization_type not in (*TAGS,'all'):raise ValueError('Unknown organization type.')
    kinds= list(TAGS) if organization_type=='all' else [organization_type]
    selectors=[]
    for kind in kinds:
        for tag in TAGS[kind]:
            for entity in ('node','way','relation'):
                selectors.append(f'{entity}{tag}(around:{int(radius)},{float(lat)},{float(lon)});')
    query='[out:json][timeout:35];('+''.join(selectors)+');out center tags;'
    error=None;data=None
    for url in OVERPASS_URLS:
        try:
            r=requests.post(url,data={'data':query},headers={'User-Agent':'ReViveAI Hackathon prototype (OpenStreetMap attribution)', 'Accept':'application/json'},timeout=35)
            r.raise_for_status();data=r.json();break
        except (requests.RequestException,ValueError) as exc:error=exc
    if data is None:raise RuntimeError(f'OpenStreetMap lookup currently unavailable: {type(error).__name__ if error else "Unknown error"}. Try again later.')
    results=[];seen=set()
    for element in data.get('elements',[]):
        osmtype,osmid=element.get('type'),element.get('id')
        if osmtype not in ('node','way','relation') or osmid is None or (osmtype,osmid) in seen:continue
        seen.add((osmtype,osmid))
        pos=element.get('center') or element
        if pos.get('lat') is None or pos.get('lon') is None:continue
        tags=element.get('tags',{})
        if tags.get('amenity')=='charity' or tags.get('shop')=='charity' or tags.get('social_facility')=='outreach':type_='donate'
        elif tags.get('shop')=='repair' or tags.get('craft')=='electronics_repair' or tags.get('service:repair')=='yes' or tags.get('service:bicycle:repair')=='yes':type_='repair'
        elif tags.get('recycling:electrical_appliances')=='yes' or tags.get('recycling:small_appliances')=='yes' or tags.get('recycling:computers')=='yes':type_='e_waste'
        else:type_='recycle'
        if organization_type!='all' and type_!=organization_type:
            # e-waste recycling sites are also general recycling candidates
            if not(organization_type=='recycle' and type_=='e_waste'):continue
        address=', '.join(v for v in [tags.get('addr:housenumber'),tags.get('addr:street'),tags.get('addr:suburb'),tags.get('addr:city')] if v)
        results.append({'id':f'{osmtype}/{osmid}','name':tags.get('name') or f'OSM {type_} location {osmid}',
                        'type':type_, 'latitude':pos['lat'],'longitude':pos['lon'],
                        'address':address or 'Address not listed in OSM',
                        'distance_km':haversine(lat,lon,pos['lat'],pos['lon']),
                        'source_url':f'https://www.openstreetmap.org/{osmtype}/{osmid}',
                        'source':'OpenStreetMap / Overpass',
                        'note':'OSM category is not proof this location accepts your specific item. Confirm before visiting.'})
    return sorted(results,key=lambda o:o['distance_km'])[:250]
