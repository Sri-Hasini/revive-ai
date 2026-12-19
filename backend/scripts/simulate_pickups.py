"""End-to-end deterministic LOCAL sandbox acceptance test (not real-world partner evidence).
Run: python -m backend.scripts.simulate_pickups
"""
import csv,tempfile,os,time
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
from backend.db import initialize,connection
from backend.security import hash_password

def main():
    with tempfile.TemporaryDirectory() as folder:
        original=os.environ.get('REVIVE_DB_PATH')
        os.environ['REVIVE_DB_PATH']=str(Path(folder)/'simulated.sqlite3')
        try:
            with TestClient(app) as client:
                with connection() as db:
                    for name,email,role in [('User','person@example.com','user'),('Fictional Organization','partner@example.com','organisation')]:
                        db.execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',(name,email,hash_password('ExamplePass123!'),role))
                def login(email):
                    r=client.post('/api/auth/login',json={'email':email,'password':'ExamplePass123!'})
                    assert r.status_code==200,r.text
                    return {'Authorization':'Bearer '+r.json()['access_token']}
                u=login('person@example.com');p=login('partner@example.com');rows=[]
                for i in range(10):
                    start=time.time()
                    request=client.post('/api/pickups',headers=u,json={'item_name':f'Example donation {i+1}','category':'Books','action':'DONATE','organization_name':'Demo Partner','area':'Test area','demo_partner':True})
                    assert request.status_code==201,request.text
                    pid=request.json()['id'];accept=client.patch(f'/api/pickups/{pid}/status',headers=p,json={'status':'accepted'})
                    assert accept.status_code==200,accept.text
                    seconds=time.time()-start
                    rows.append({'pickup_id':pid,'mode':'sandbox_test_partner','accepted':True,'seconds_to_accept':round(seconds,3),'under_2_hours':seconds<=7200})
                Path('evidence').mkdir(exist_ok=True)
                path=Path('evidence/simulated_pickup_acceptance.csv')
                with path.open('w',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
                passed=sum(r['under_2_hours'] for r in rows)
                print(f'SANDBOX-only acceptance: {passed}/{len(rows)} ({100*passed/len(rows):.1f}%) within 2h; evidence: {path}')
                print('This measures automated in-app test acceptance, NOT participation or response time of any actual organization.')
        finally:
            if original is None:os.environ.pop('REVIVE_DB_PATH',None)
            else:os.environ['REVIVE_DB_PATH']=original
if __name__=='__main__':main()
