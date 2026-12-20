import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.db import initialize,connection
from backend.security import hash_password
from backend.main import app
from backend.rate_limit import reset_rate_limits_for_tests
from backend.services.phase2_recommender import evaluate

@pytest.fixture
def client(tmp_path,monkeypatch):
    reset_rate_limits_for_tests()
    monkeypatch.setenv('REVIVE_DB_PATH',str(tmp_path/'test.sqlite3'))
    with TestClient(app) as c:yield c

def user(client,email='sample@example.com',password='TestPass123!'):
    data=client.post('/api/auth/register',json={'name':'Example User','email':email,'password':password})
    assert data.status_code==201,data.text
    return {'Authorization':'Bearer '+data.json()['access_token']}

def org(client):
    with connection() as db:
        db.execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',('Demo Partner','partner@example.com',hash_password('DemoPass123!'),'organisation'))
    response=client.post('/api/auth/login',json={'email':'partner@example.com','password':'DemoPass123!'})
    assert response.status_code==200,response.text
    return {'Authorization':'Bearer '+response.json()['access_token']}

def test_heartbeat(client):
    r=client.get('/api/health'); assert r.status_code==200 and r.json()['phase']=='R1/R2/R3/R4/R5'

def test_dynamic_questions(client):
    q=client.get('/api/decisions/categories').json()['questions']
    assert len(q['Electronics'])>0 and q['Plastic']==[]

def test_missing_electronics_question(client):
    r=client.post('/api/decisions/recommend',json={'item_name':'Phone','category':'Electronics','condition':'good'})
    assert r.status_code==422

def test_recommendations_all_five(client):
    response=client.post('/api/decisions/recommend',json={'item_name':'Laptop','category':'Electronics','condition':'good','answers':{'working':'yes','fault':'none'},'desired_action':'RESALE'})
    assert response.status_code==200,response.text
    assert response.json()['recommended_action']=='RESALE'
    broken=client.post('/api/decisions/recommend',json={'item_name':'Laptop','category':'Electronics','condition':'poor','answers':{'working':'no','fault':'power'},'desired_action':'RESALE'})
    assert broken.status_code==200
    assert broken.json()['recommended_action']=='REPAIR' and not broken.json()['resale_suitable']
    assert evaluate('Chair','Furniture','good',{'stable':'yes','damage':'none'},'REUSE')['recommended_action']=='REUSE'

def test_auth_and_cross_user_pickup_receipt(client):
    u=user(client)
    partner=org(client)
    bad=client.get('/api/pickups/inbox',headers=u)
    assert bad.status_code==403
    request=client.post('/api/pickups',headers=u,json={'item_name':'Study table','category':'Furniture','action':'DONATE','organization_name':'Demo Partner (simulated)','demo_partner':True,'area':'Example city'})
    assert request.status_code==201,request.text
    pickup_id=request.json()['id']
    assert client.get('/api/pickups/inbox',headers=partner).json()['pickups'][0]['id']==pickup_id
    assert client.patch(f'/api/pickups/{pickup_id}/status',headers=u,json={'status':'accepted'}).status_code==403
    assert client.patch(f'/api/pickups/{pickup_id}/status',headers=partner,json={'status':'accepted'}).status_code==200
    assert client.patch(f'/api/pickups/{pickup_id}/status',headers=partner,json={'status':'completed'}).status_code==200
    receipt=client.get(f'/api/pickups/{pickup_id}/receipt',headers=u)
    assert receipt.status_code==200 and receipt.content.startswith(b'%PDF-')
    another=user(client,'other@example.com')
    assert client.get(f'/api/pickups/{pickup_id}/receipt',headers=another).status_code==403

def test_external_osm_not_impersonated(client):
    u=user(client);partner=org(client)
    r=client.post('/api/pickups',headers=u,json={'item_name':'Glass bottles','category':'Glass','action':'RECYCLE','organization_name':'Real OSM Point','organization_source':'https://www.openstreetmap.org/node/123','area':'Example city','demo_partner':False})
    assert r.status_code==201
    assert 'not transmitted' in r.json()['note']
    assert client.patch(f'/api/pickups/{r.json()["id"]}/status',headers=partner,json={'status':'accepted'}).status_code==403

def test_resale_and_in_app_enquiry(client):
    seller=user(client)
    r=client.post('/api/marketplace/listings',headers=seller,json={'title':'Used chair','category':'Furniture','condition':'good','price':350,'description':'Wooden chair in good condition','general_area':'Example city','specs':{'material':'wood'}})
    assert r.status_code==201,r.text
    listing_id=r.json()['id']
    assert client.get('/api/marketplace/listings').json()['listings'][0]['title']=='Used chair'
    buyer=user(client,'buyer@example.com')
    r=client.post(f'/api/marketplace/listings/{listing_id}/interest',headers=buyer,json={'message':'Can we arrange a viewing through this app?'})
    assert r.status_code==201
    assert client.get('/api/marketplace/inquiries',headers=seller).json()['inquiries'][0]['buyer']=='Example User'

def test_image_rejects_nonimage(client):
    r=client.post('/api/ai/analyze',data={'category':'Electronics','mode':'single'},files={'file':('bad.png',b'not a real png','image/png')})
    assert r.status_code==400



def admin(client):
    with connection() as db:
        db.execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',('Demo Admin','admin@example.com',hash_password('AdminPass123!'),'admin'))
    response=client.post('/api/auth/login',json={'email':'admin@example.com','password':'AdminPass123!'})
    assert response.status_code==200,response.text
    return {'Authorization':'Bearer '+response.json()['access_token']}


def test_r4_admin_audit_is_role_protected(client):
    u=user(client)
    assert client.get('/api/admin/audit',headers=u).status_code==403
    assert client.get('/api/admin/audit').status_code==401
    assert client.post('/api/items',headers=u,json={
        'name':'Old phone','category':'Electronics','condition':'good',
        'selected_action':'REPAIR','answers':{'working':'yes'}
    }).status_code==201
    a=admin(client)
    response=client.get('/api/admin/audit',headers=a)
    assert response.status_code==200,response.text
    actions=[entry['action'] for entry in response.json()['audit']]
    assert 'register' in actions and 'save_item' in actions
    assert 'password_hash' not in response.text and 'access_token' not in response.text


def test_r4_login_rate_limit_returns_429(client):
    payload={'email':'missing@example.com','password':'wrong-password'}
    statuses=[client.post('/api/auth/login',json=payload).status_code for _ in range(9)]
    assert statuses[:8]==[401]*8
    assert statuses[8]==429


def test_r4_organization_pickup_inbox_does_not_expose_internal_user_ids(client):
    u=user(client)
    partner=org(client)
    created=client.post('/api/pickups',headers=u,json={
        'item_name':'Desk','category':'Furniture','action':'DONATE',
        'organization_name':'Demo Partner','demo_partner':True,'area':'Example city',
        'note':'private household note'
    })
    assert created.status_code==201
    payload=client.get('/api/pickups/inbox',headers=partner).json()['pickups'][0]
    assert 'user_id' not in payload and 'organisation_user_id' not in payload
    assert 'note' not in payload
