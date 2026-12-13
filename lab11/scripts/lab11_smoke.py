"""Exercise the deployed Java API, persistent data and the demo role boundaries."""
import argparse,json,time,urllib.request,urllib.error
from pathlib import Path
from datetime import date

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--base',default='http://localhost:8080');ap.add_argument('--check-persistence',action='store_true');args=ap.parse_args()
    root=Path(__file__).resolve().parents[1];out=root/'evidence/lab11_http_smoke.json';out.parent.mkdir(exist_ok=True)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));checks=[]
    def request(path,method='GET',data=None,expect=200,role='ADMINISTRATOR',reader='00000000-0000-0000-0000-000000000001',text=False):
        req=urllib.request.Request(args.base+path,data=None if data is None else json.dumps(data).encode(),method=method,headers={'Content-Type':'application/json','X-Demo-Role':role,'X-Reader-Id':reader})
        try:
            with opener.open(req,timeout=12) as res:status=res.status;body=res.read().decode()
        except urllib.error.HTTPError as e:status=e.code;body=e.read().decode()
        assert status==expect,(path,status,expect,body)
        return body if text else json.loads(body or '{}')
    for i in range(40):
        try:
            assert request('/health').get('status')=='UP'
            break
        except Exception:
            if i==39:raise
            time.sleep(1)
    checks.append('health')
    if args.check_persistence:
        result=json.loads(out.read_text());ids=result['created']
        assert any(x['id']==ids['reader'] for x in request('/api/readers'))
        assert any(x['id']==ids['edition'] for x in request('/api/editions'))
        assert any(x['id']==ids['loan'] and x['status']=='RETURNED' for x in request('/api/loans'))
        assert request('/api/notifications/'+ids['notification'])['state']=='SENT'
        result['restart_persistence']='PASS';out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('PASS: database contents survived application restart');return
    request('/api/dashboard',role='READER',expect=409)
    request('/api/notifications',role='VISITOR',expect=409)
    books=request('/api/editions');assert len(books)>=18
    assert len(request('/api/readers'))>=24 and len(request('/api/copies'))>=54
    checks.append('seeded catalogue, copies and readers')
    reader=request('/api/readers','POST',{'name':'Перевірка API','email':'smoke@demo.university.example','validUntil':str(date(date.today().year+1,12,31))})['id']
    edition_data={'title':'Тест наскрізних операцій','author':'Тестовий автор','category':'Перевірка','year':2025,'copies':2,'isbn':'TEST-API','description':'Тестовий матеріал для перевірки API.','downloadAllowed':True}
    edition=request('/api/editions','POST',edition_data)['id'];copies=[c for c in request('/api/copies') if c['edition_id']==edition]
    assert len(copies)==2;checks.append('create reader, edition and copies')
    booking=request('/api/reservations','POST',{'readerId':reader,'copyId':copies[0]['id'],'confirmed':True},expect=201)
    nid=booking['notificationId'];assert booking['code']=='SAVED';checks.append('atomic reservation + notification')
    request('/api/notifications/'+nid+'/process','POST',{})
    n=request('/api/notifications/'+nid);assert n['state']=='SENT' and n['snapshot']['attempts']==1;checks.append('worker and current callback persisted')
    loan=request('/api/loans','POST',{'readerId':reader,'copyId':copies[0]['id']})['id']
    request('/api/loans/'+loan+'/renew','POST',{})
    request('/api/loans/'+loan+'/renew','POST',{},expect=409)
    request('/api/loans/'+loan+'/return','POST',{})
    checks.append('issue owned reservation, renew once and return')
    booking2=request('/api/reservations','POST',{'readerId':reader,'copyId':copies[1]['id'],'confirmed':True},expect=201)
    request('/api/reservations/'+booking2['reservationId']+'/cancel','POST',{})
    checks.append('cancel without deleting reservation history')
    request('/api/readers/'+reader+'/block','POST',{'blocked':True})
    request('/api/reservations','POST',{'readerId':reader,'copyId':copies[1]['id'],'confirmed':True},expect=403)
    request('/api/readers/'+reader+'/block','POST',{'blocked':False})
    request('/api/readers/'+reader+'/roles','POST',{'roles':['READER','LIBRARIAN']})
    checks.append('reader eligibility, blocking and role update')
    edition_data['title']='Тест наскрізних операцій · оновлено';request('/api/editions/'+edition,'PUT',edition_data)
    assert 'Демонстраційний електронний матеріал' in request('/api/editions/'+edition+'/download',reader=reader,role='READER',text=True)
    checks.append('edit edition and authorized electronic download')
    request('/api/loans','POST',{'readerId':reader,'copyId':copies[1]['id']},expect=409,role='VISITOR')
    request('/api/readers/'+reader+'/roles','POST',{'roles':[]},expect=409)
    checks.append('rejected demo-role operation and invalid roles')
    stats=request('/api/dashboard');analytics=request('/api/analytics?days=30');logs=request('/api/audit')
    assert stats['editions']>=19 and len(analytics['daily'])==14
    assert any(x['action_code']=='LOAN_RENEWED' and x['entity_id']==loan for x in logs)
    reservations=request('/api/reservations');notices=request('/api/notifications')
    assert len({x['id'] for x in notices})==len(notices)==len(reservations)
    assert {x['id'] for x in reservations}=={x['reservation_id'] for x in notices}
    checks.append('live statistics, audit and 1:1 persisted pair')
    result={'status':'PASS','checks':checks,'created':{'reader':reader,'edition':edition,'loan':loan,'notification':nid},'database':'PostgreSQL in deployment / native validation','restart_persistence':'NOT_RUN'}
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('PASS:',len(checks),'HTTP smoke checks')

if __name__=='__main__':main()
