"""Real nearby OpenStreetMap POI lookup for ReVive AI's R2 map.

These are *candidate* places, never verified partners. In particular, OSM data
cannot establish that an NGO currently accepts a certain item or offers pickup.
"""
from __future__ import annotations

import math
import json
import os
from pathlib import Path
import re
import time
from functools import lru_cache
from urllib.parse import urlparse

import requests

OVERPASS_URLS = (
    'https://overpass-api.de/api/interpreter',
    'https://overpass.private.coffee/api/interpreter',
    'https://overpass.osm.lat/api/interpreter',
)

# Overpass nwr queries fetch nodes, ways and relations together.
# Selectors are candidates for the particular item category, NOT assertions that
# an individual venue actually offers repair, donation collection or pickup.
REPAIR_TAGS = {
    'electronics': [
        '["shop"~"^(mobile_phone|computer|electronics|appliance_repair|repair)$"]',
        '["craft"="electronics_repair"]',
        '["repair"="yes"]',
        '["service:repair"="yes"]',
    ],
    'furniture': [
        '["craft"~"^(carpenter|upholsterer|cabinet_maker)$"]',
        '["shop"~"^(repair|furniture)$"]',
        '["repair"="yes"]',
    ],
    'clothing': [
        '["shop"~"^(tailor|sewing|repair|dry_cleaning)$"]',
        '["craft"~"^(tailor|sewing|dressmaker)$"]',
        '["repair"="yes"]',
    ],
    'books': [
        '["craft"="bookbinder"]',
        '["shop"="repair"]',
    ],
    'home essentials': [
        '["shop"~"^(appliance_repair|electronics|repair|hardware)$"]',
        '["craft"~"^(carpenter|electrician|electronics_repair)$"]',
    ],
    'other': [
        '["shop"="repair"]',
        '["repair"="yes"]',
    ],
}
# OSM often has few explicitly tagged donation centres in smaller towns.
# Broad-but-relevant candidates are included with clear unverified notices.
DONATION_TAGS = [
    '["shop"="charity"]',
    '["amenity"="freeshop"]',
    '["amenity"="social_facility"]',
    '["office"~"^(ngo|charity)$"]',
    '["charity"="yes"]',
    '["donation_of_goods"]',
    '["shop"="second_hand"]',
]
RECYCLING_TAGS = [
    '["amenity"="recycling"]',
    '["shop"="recycling"]',
]
EWASTE_TAGS = [
    '["amenity"="recycling"]["recycling:electrical_appliances"="yes"]',
    '["amenity"="recycling"]["recycling:computers"="yes"]',
    '["amenity"="recycling"]["recycling:small_appliances"="yes"]',
]


def haversine(lat, lon, target_lat, target_lon):
    a1, a2 = math.radians(lat), math.radians(target_lat)
    da, db = a2-a1, math.radians(target_lon-lon)
    h = math.sin(da/2)**2 + math.cos(a1)*math.cos(a2)*math.sin(db/2)**2
    return round(12742 * math.asin(min(1, math.sqrt(h))), 2)


def _selectors(kind, category):
    category = (category or 'other').strip().lower()
    if kind == 'repair':
        return REPAIR_TAGS.get(category, REPAIR_TAGS['other'])
    if kind == 'donate':
        tags = DONATION_TAGS[:]
        if category == 'books':
            tags.append('["amenity"="public_bookcase"]')
        return tags
    if kind == 'e_waste':
        return EWASTE_TAGS
    if kind == 'recycle':
        return RECYCLING_TAGS
    return list(dict.fromkeys(REPAIR_TAGS['other'] + DONATION_TAGS + RECYCLING_TAGS))


def _query(lat, lon, radius, kind, category):
    around = f'(around:{int(radius)},{float(lat):.6f},{float(lon):.6f})'
    clauses = ''.join(f'nwr{selector}{around};' for selector in _selectors(kind, category))
    return f'[out:json][timeout:18];({clauses});out center tags;'


def _safe_site(raw):
    if not raw:
        return None
    raw = str(raw).strip()
    if not raw.startswith(('https://', 'http://')):
        return None
    parts = urlparse(raw)
    return raw if parts.hostname else None


def _normalize_tag(t):
    return re.sub(r'[^a-z0-9]+', ' ', str(t or '').lower()).strip()


def _candidate_details(tags, kind, category):
    category = (category or '').strip().lower()
    shop = _normalize_tag(tags.get('shop'))
    craft = _normalize_tag(tags.get('craft'))
    amenity = _normalize_tag(tags.get('amenity'))
    office = _normalize_tag(tags.get('office'))
    description = ' '.join(_normalize_tag(tags.get(k)) for k in ('name', 'description', 'services', 'repair', 'donation_of_goods'))

    if kind == 'repair':
        if category == 'electronics':
            matched = shop in ('mobile phone', 'computer', 'appliance repair') or craft == 'electronics repair'
            reason = 'Electronics/mobile/computer repair-category listing' if matched else 'Possible electronics service; repair availability unverified'
        elif category == 'furniture':
            matched = craft in ('carpenter', 'upholsterer', 'cabinet maker')
            reason = 'Carpentry/upholstery listing' if matched else 'Possible furniture repair service; please verify'
        elif category == 'clothing':
            matched = shop in ('tailor','sewing') or craft in ('tailor','sewing','dressmaker')
            reason = 'Tailoring/clothing service listing' if matched else 'Possible garment repair service; please verify'
        elif category == 'books':
            matched = craft == 'bookbinder'
            reason = 'Bookbinding listing' if matched else 'General repair listing; verify book repairs'
        else:
            matched = shop == 'repair' or tags.get('repair') == 'yes'
            reason = 'Repair-related listing' if matched else 'Possible repair location; please verify'
        return reason, ('strong' if matched else 'possible')

    if kind == 'donate':
        # OSM POI tags rarely state which items an NGO actually accepts. Promote
        # explicit item mentions, but never claim they accept a donation without
        # directly verifying with the organization.
        item_words = {
            'electronics': ('electronic', 'computer', 'laptop', 'phone', 'mobile', 'device'),
            'furniture': ('furniture', 'chair', 'table', 'bed'),
            'clothing': ('cloth', 'garment', 'textile', 'apparel'),
            'books': ('book', 'library', 'textbook'),
            'plastic': ('plastic',), 'paper': ('paper',),
            'glass': ('glass',), 'metal': ('metal',),
            'home essentials': ('household', 'home good', 'appliance'),
        }
        explicit = any(word in description for word in item_words.get(category, ()))
        if amenity == 'public bookcase':
            return 'Book exchange/reuse point; check local rules before leaving books', 'strong'
        if explicit and (shop == 'charity' or amenity == 'freeshop' or tags.get('donation_of_goods')):
            return f'OSM description mentions {category}; contact to confirm current acceptance', 'strong'
        if shop == 'charity' or amenity == 'freeshop' or tags.get('donation_of_goods'):
            return f'Donation/reuse candidate; acceptance of {category} not confirmed', 'possible'
        if office in ('ngo', 'charity') or amenity == 'social facility':
            return f'NGO/social organization; accepting {category} is not confirmed', 'possible'
        return f'Second-hand shop; may not accept donated {category}', 'possible'

    if kind in ('e_waste', 'recycle'):
        if kind == 'e_waste':
            return 'Recycling location tagged for electrical appliances; confirm accepted items', 'strong'
        item_keys = {'clothing':'clothes', 'plastic':'plastic', 'glass':'glass', 'paper':'paper', 'metal':'metal', 'electronics':'electrical_appliances'}
        item_key = item_keys.get(category)
        matched = bool(item_key and tags.get('recycling:'+item_key) == 'yes')
        return (f'Explicitly tagged for {item_key} recycling' if matched else 'General recycling location; ask if this material is accepted'), ('strong' if matched else 'possible')
    return 'Candidate location; verify before visiting', 'possible'


def _request_overpass(query):
    failures=[]
    for url in OVERPASS_URLS:
        try:
            response=requests.post(
                url, data={'data':query},
                headers={'Accept':'application/json', 'User-Agent':'ReViveAI-Phase2/1.1 (local educational project)'},
                timeout=(3, 7),
            )
            response.raise_for_status()
            payload=response.json()
            if not isinstance(payload, dict) or 'elements' not in payload:
                raise ValueError('Overpass response did not include elements')
            return payload
        except (requests.RequestException, ValueError) as exc:
            failures.append(f'{urlparse(url).hostname}: {type(exc).__name__}')
    raise RuntimeError('OpenStreetMap Overpass services did not respond. Try a smaller radius or retry shortly. ('+', '.join(failures)+')')


@lru_cache(maxsize=96)
def _fetch_cached(round_lat, round_lon, radius, kind, category):
    data = _request_overpass(_query(round_lat, round_lon, radius, kind, category))
    return data


def find_nearby_organizations(lat, lon, organization_type='all', radius=10000, category=None):
    if not -90<=lat<=90 or not -180<=lon<=180:
        raise ValueError('Invalid coordinates.')
    if not 500 <= radius <= 100000:
        raise ValueError('Radius must be between 500 and 100000 metres.')
    if organization_type not in ('repair','donate','recycle','e_waste','all'):
        raise ValueError('Unknown organization type.')
    category=(category or 'Other').strip()
    # Slight coordinate rounding allows repeated queries from the same place to use cache.
    payload=_fetch_cached(round(lat,4), round(lon,4), radius, organization_type, category)
    results=[]
    seen=set()
    for e in payload.get('elements', []):
        typ, eid = e.get('type'), e.get('id')
        if typ not in ('node','way','relation') or eid is None or (typ,eid) in seen:
            continue
        seen.add((typ,eid))
        pos=e.get('center') or e
        if pos.get('lat') is None or pos.get('lon') is None:
            continue
        tags=e.get('tags') or {}
        if not isinstance(tags,dict):
            continue
        distance=haversine(lat,lon,float(pos['lat']),float(pos['lon']))
        if distance > radius/1000.0 + 0.1:
            continue
        reason,strength=_candidate_details(tags,organization_type,category)
        name=tags.get('name') or tags.get('operator') or f'Unnamed {organization_type} location (OSM {eid})'
        address=', '.join(str(tags[k]).strip() for k in ('addr:housenumber','addr:street','addr:suburb','addr:city') if tags.get(k))
        result={
            'id':f'{typ}/{eid}', 'name':name,'type':organization_type,
            'latitude':float(pos['lat']), 'longitude':float(pos['lon']),
            'address':address or 'Address not recorded in OpenStreetMap',
            'distance_km':distance,
            'source_url':f'https://www.openstreetmap.org/{typ}/{eid}',
            'source':'OpenStreetMap / Overpass',
            'match_reason':reason,
            'match_strength':strength,
            'phone':tags.get('contact:phone') or tags.get('phone'),
            'website':_safe_site(tags.get('website') or tags.get('contact:website')),
            'note':'Potential location, not an authorized partner. Item acceptance, pricing and pickup availability must be confirmed independently.',
        }
        results.append(result)
    # Show explicit category/type matches first, then nearest.
    return sorted(results,key=lambda x:(x['match_strength']!='strong',x['distance_km']))[:250]


# Optional verified places, collected by the team with source URL and coordinates.
# No synthetic business pins are generated. The shipped file is intentionally empty.
CURATED_FILE = Path(__file__).resolve().parent.parent / 'data' / 'verified_organizations.json'
PHOTON_URL = os.environ.get('PHOTON_API_URL', 'https://photon.komoot.io/api/')
PHOTON_SEARCHES = {
    'repair': {
        'electronics': ('mobile phone repair', 'computer repair'),
        'furniture': ('carpenter', 'upholstery'),
        'clothing': ('tailor', 'alterations'),
        'books': ('bookbinder',),
        'home essentials': ('appliance repair',),
        'other': ('repair shop',),
    },
    'donate': {'books': ('charity', 'book donation'), 'other': ('charity', 'ngo')},
    'recycle': {'other': ('recycling centre',)},
    'e_waste': {'other': ('electronics recycling',)},
}


def _curated(lat, lon, kind, radius, category):
    """Filter user-verified entries by distance and supported action/category."""
    try:
        records = json.loads(CURATED_FILE.read_text(encoding='utf-8'))
        if not isinstance(records, list):
            return []
    except (OSError, ValueError):
        return []
    result = []
    for i, row in enumerate(records):
        try:
            name = str(row['name']).strip()
            a, b = float(row['latitude']), float(row['longitude'])
            source = str(row['source_url']).strip()
            actions = [str(x).lower() for x in row.get('actions', [])]
            categories = [str(x).lower() for x in row.get('categories', [])]
            if not (name and source.startswith('https://') and -90<=a<=90 and -180<=b<=180):
                continue
            if kind != 'all' and kind not in actions: continue
            if categories and category.lower() not in categories and 'all' not in categories: continue
            dist = haversine(lat,lon,a,b)
            if dist > radius/1000: continue
            result.append({'id':f'curated:{i}','name':name,'type':kind,
                'latitude':a,'longitude':b,'distance_km':dist,
                'address':str(row.get('address') or 'Contact organization for address'),
                'source_url':source,'source':'Team-curated sourced location',
                'match_reason':'Team-sourced candidate for '+str(category or 'this item')+'. Confirm acceptance directly.',
                'match_strength':'strong', 'phone':row.get('phone'),
                'website':_safe_site(row.get('website')),
                'note':'Sourced candidate; acceptance and pickup are NOT confirmed unless separately documented.'})
        except (KeyError, TypeError, ValueError):
            continue
    return result


def _photon_candidates(lat, lon, kind, radius, category):
    """Fallback text search using OSM-based Photon. This is not an exhaustive POI query.

    Public Photon is a demo geocoder; cache lookups and use sparingly.
    """
    searches = PHOTON_SEARCHES.get(kind, PHOTON_SEARCHES['recycle'])
    queries = searches.get(category.lower(), searches['other'])
    km = radius/1000.0
    dlat = radius / 111_000
    dlon = radius / max(10_000, 111_000*math.cos(math.radians(lat)))
    box = [max(-180,lon-dlon),max(-90,lat-dlat),min(180,lon+dlon),min(90,lat+dlat)]
    results=[]
    seen=set()
    failures=[]
    for q in queries[:2]:
        try:
            r=requests.get(PHOTON_URL,
                params={'q':q,'lat':lat,'lon':lon,'bbox':','.join(f'{c:.5f}' for c in box),'limit':40},
                headers={'Accept':'application/json','User-Agent':'ReViveAI-Hackathon/1.1 (educational app)'},
                timeout=(3,6))
            r.raise_for_status()
            feats=r.json().get('features', [])
            if not isinstance(feats,list): raise ValueError('No features array')
            for f in feats:
                props=f.get('properties') or {}
                xy=(f.get('geometry') or {}).get('coordinates') or []
                if len(xy)<2:continue
                a,b=float(xy[1]),float(xy[0])
                dist=haversine(lat,lon,a,b)
                if dist > km:continue
                osm_id=props.get('osm_id')
                osm_type={'N':'node','W':'way','R':'relation','node':'node','way':'way','relation':'relation'}.get(str(props.get('osm_type')),'node')
                place_name=str(props.get('name') or '').strip()
                if not place_name or not osm_id:continue
                record_id=f'{osm_type}/{osm_id}'
                if record_id in seen:continue
                seen.add(record_id)
                tags={props.get('osm_key','shop'):props.get('osm_value','')}
                reason,strength=_candidate_details(tags,kind,category)
                addr=', '.join(str(props[k]) for k in ('housenumber','street','district','city','state') if props.get(k)) or 'Address unavailable; check map'
                results.append({'id':record_id,'name':place_name,'type':kind,
                    'latitude':a,'longitude':b,'distance_km':dist,'address':addr,
                    'source_url':f'https://www.openstreetmap.org/{record_id}',
                    'source':'OpenStreetMap via Photon search',
                    'match_reason':reason+' (Photon text-search candidate)',
                    'match_strength':strength, 'phone':None,'website':None,
                    'note':'OSM search candidate, not an authorized partner. Verify services and item acceptance.'})
        except (requests.RequestException,ValueError,KeyError,TypeError) as exc:
            failures.append(type(exc).__name__)
    return sorted(results,key=lambda o:(o['match_strength']!='strong',o['distance_km']))[:70], failures


@lru_cache(maxsize=96)
def _live_fallback_cached(lat,lon,radius,kind,category):
    return _photon_candidates(lat,lon,kind,radius,category)



# Geoapify Places is a more reliable hosted OSM POI search than public Overpass.
# Requires GEOAPIFY_API_KEY in the project-root .env. Never fabricate locations.
# The Geoapify free tier uses OSM data, so regional coverage is still incomplete.
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2] / '.env')

GEOAPIFY_CATEGORIES = {
    'repair': {
        'electronics': ['commercial.elektronics', 'service.electrician'],
        'furniture': ['service.carpenter', 'commercial.furniture_and_interior'],
        'clothing': ['service.tailor'],
        'books': ['commercial.books'],
        'home essentials': ['service.electrician', 'service.carpenter'],
        'other': ['service.carpenter', 'service.tailor'],
    },
    'donate': {
        'other': ['office.charity', 'office.non_profit', 'service.social_facility'],
    },
    'recycle': {
        'other': ['service.recycling.centre'],
    },
    'e_waste': {
        'other': ['service.recycling.centre'],
    },
}


def _geoapify_candidates(lat, lon, kind, radius, category):
    """Return provider-backed POIs in the same JSON format as existing map pins.

    Candidate labels do not establish item acceptance, repair capabilities or pickup.
    """
    api_key = os.environ.get('GEOAPIFY_API_KEY', '').strip()
    if not api_key:
        return [], 'Geoapify not configured (GEOAPIFY_API_KEY absent).'
    requested_kind = kind if kind in GEOAPIFY_CATEGORIES else 'repair'
    cats_for_kind = GEOAPIFY_CATEGORIES[requested_kind]
    selected = cats_for_kind.get(category.strip().lower(), cats_for_kind['other'])
    params = {
        'categories': ','.join(selected),
        'filter': f'circle:{lon:.6f},{lat:.6f},{int(radius)}',
        'bias': f'proximity:{lon:.6f},{lat:.6f}',
        'limit': 50,
        'apiKey': api_key,
    }
    try:
        resp = requests.get('https://api.geoapify.com/v2/places', params=params,
                            headers={'Accept':'application/json'}, timeout=(4, 9))
        resp.raise_for_status()
        payload = resp.json()
        features = payload.get('features', [])
        if not isinstance(features, list):
            raise ValueError('No places array received')
    except (requests.RequestException, ValueError, TypeError) as exc:
        return [], f'Geoapify request failed ({type(exc).__name__}). Check API key, quotas, and internet connectivity.'

    places = []
    dedup = set()
    for feature in features:
        try:
            props = feature.get('properties') or {}
            xy = (feature.get('geometry') or {}).get('coordinates') or []
            if len(xy) < 2:
                continue
            place_lon, place_lat = float(xy[0]), float(xy[1])
            if not (-90 <= place_lat <= 90 and -180 <= place_lon <= 180):
                continue
            km = haversine(lat, lon, place_lat, place_lon)
            if km > radius / 1000 + .1:
                continue
            name = str(props.get('name') or '').strip()
            # Unnamed bins or generic facilities are not useful as shop pins.
            if not name:
                continue
            place_id = str(props.get('place_id') or f'{place_lat:.5f},{place_lon:.5f}')
            if place_id in dedup:
                continue
            dedup.add(place_id)
            category_tags = [str(x).lower() for x in (props.get('categories') or [])]
            actual_kind = kind
            if kind == 'all':
                if any('recycling' in x for x in category_tags):
                    actual_kind = 'recycle'
                elif any('charity' in x or 'non_profit' in x or 'social_facility' in x for x in category_tags):
                    actual_kind = 'donate'
                else:
                    actual_kind = 'repair'
            if actual_kind == 'donate':
                reason = 'Charity/social organization; ask whether it currently accepts this item.'
            elif actual_kind in ('recycle', 'e_waste'):
                reason = 'Recycling-related listing; confirm accepted materials.'
            else:
                reason = 'Possible repair or related retail service; confirm it repairs your item.'
            # Never label category-matched places as confirmed item-specific partners.
            address = str(props.get('formatted') or props.get('address_line2') or
                          'Address missing; check source map').strip()
            # Give the user a location-specific link without inventing a business URL.
            source_url = f'https://www.openstreetmap.org/?mlat={place_lat:.6f}&mlon={place_lon:.6f}#map=18/{place_lat:.6f}/{place_lon:.6f}'
            website = props.get('website') or props.get('contact', {}).get('website') if isinstance(props.get('contact'),dict) else props.get('website')
            places.append({
                'id': f'geoapify:{place_id}', 'name': name, 'type': actual_kind,
                'latitude': place_lat, 'longitude': place_lon, 'distance_km': km,
                'address': address,
                'source_url': source_url, 'source': 'Geoapify / OpenStreetMap',
                'match_reason': reason,
                'match_strength': 'possible',
                'phone': props.get('contact',{}).get('phone') if isinstance(props.get('contact'),dict) else None,
                'website': _safe_site(website),
                'note': 'Candidate venue, not a verified partner. Phone or website confirmation required.'
            })
        except (TypeError, ValueError, AttributeError):
            continue
    places.sort(key=lambda x:x['distance_km'])
    return places, ''


@lru_cache(maxsize=128)
def _geoapify_cached(lat,lon,radius,kind,category):
    return _geoapify_candidates(lat,lon,kind,radius,category)


def find_nearby_with_status(lat,lon,organization_type='all',radius=10000,category=None):
    if not -90<=lat<=90 or not -180<=lon<=180:
        raise ValueError('Invalid coordinates.')
    if not 500 <= radius <= 100000:
        raise ValueError('Radius must be between 500 and 100000 metres.')
    if organization_type not in ('repair','donate','recycle','e_waste','all'):
        raise ValueError('Unknown organization type.')
    category=(category or 'Other').strip()
    entries=_curated(lat,lon,organization_type,radius,category)
    provider=['Team-curated'] if entries else []
    warnings=[]
    # First choice: hosted Places API. Faster and more predictable than public Overpass.
    # If no Geoapify key is set, the existing OSM providers still work.
    if organization_type=='all':
        requested_kinds=('repair','donate','recycle')
    else:
        requested_kinds=(organization_type,)
    for current in requested_kinds:
        api_places, api_warning = _geoapify_cached(round(lat,4),round(lon,4),radius,current,category.lower())
        entries.extend(api_places)
        if api_places: provider.append('Geoapify Places (OSM)')
        if api_warning and 'not configured' not in api_warning: warnings.append(api_warning)
    # Only hit public Overpass/Photon when no hosted places were found.
    if not entries:
        try:
            fetched=find_nearby_organizations(lat,lon,organization_type,radius,category)
            entries+=fetched
            provider.append('OpenStreetMap Overpass')
        except RuntimeError as exc:
            warnings.append('Overpass unavailable: '+str(exc))
    if not entries:
        # Photon is secondary: search OSM place names, never invent places.
        if organization_type=='all':
            selections=('repair','donate','recycle')
        else: selections=(organization_type,)
        for current in selections:
            fall,errors=_live_fallback_cached(round(lat,4),round(lon,4),radius,current,category.lower())
            entries+=fall
            if fall: provider.append('OpenStreetMap Photon')
            if errors: warnings.append('Photon lookup error: '+', '.join(errors))
    dedup={}
    for r in entries:
        key=r.get('id')
        if key not in dedup or r.get('source','').startswith('Team-curated'):
            dedup[key]=r
    final=sorted(dedup.values(),key=lambda x:(x['match_strength']!='strong',x['distance_km']))[:100]
    warning=' '.join(warnings)
    if not final and not os.environ.get('GEOAPIFY_API_KEY', '').strip():
        warnings.insert(0, 'Geoapify Places key is missing. Add GEOAPIFY_API_KEY to the project-root .env and restart the app for hosted POI search.')
        warning=' '.join(warnings)
    if not final and not warning:
        warning='Geoapify and OpenStreetMap returned no matching, named nearby places for this category. This is incomplete map coverage, not proof that no repair shops exist. Use the Google Maps fallback.'
    return {'count':len(final),'organizations':final,'geoapify_configured':bool(os.environ.get('GEOAPIFY_API_KEY','').strip()),
        'providers':list(dict.fromkeys(provider)),
        'search_warning':warning[:750],
        'coverage_note':'Real provider-backed records or team-curated sourced entries. These are NOT verified pickup partners.'}
