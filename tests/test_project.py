import pytest
from fastapi.testclient import TestClient
from app.engine import infer, SYMPTOMS, RULES
from app.main import app

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('HEALTH_DB_PATH', str(tmp_path/'history.db'))
    with TestClient(app) as c:
        yield c

def test_chain():
    r=infer(['发烧','咳嗽','流鼻涕','喉咙痛'])
    assert r['candidates']==['感冒']
    assert [s['id'] for s in r['trace']]==['R01','R02']

def test_multiple_candidates_retained():
    assert set(infer(['发烧','咳嗽','流鼻涕','喉咙痛','打喷嚏','鼻塞'])['candidates'])=={'感冒','鼻炎'}

def test_aliases():
    assert infer(['发热','咳嗽','流鼻涕','高热','全身酸痛'])['candidates']==['流感']

def test_intermediate_not_input():
    assert '呼吸道感染' not in SYMPTOMS
    with pytest.raises(ValueError): infer(['呼吸道感染'])

def test_no_match():
    r=infer(['咳嗽'])
    assert r['status']=='insufficient' and r['trace']==[]

def test_duplicate_normalized():
    assert infer(['发热',' 发烧 '])['symptoms']==['发烧']

@pytest.mark.parametrize('rule',[r for r in RULES if r['kind']=='疾病' and '呼吸道感染' not in r['conditions']],ids=lambda r:r['id'])
def test_each_direct_rule(rule):
    assert rule['conclusion'] in infer(rule['conditions'])['candidates']

def test_page_and_catalog(client):
    assert client.get('/').status_code==200
    assert client.get('/api/health').json()['mode']=='rules-only'
    assert client.get('/api/symptoms').json()['rule_count']==15

@pytest.mark.parametrize('body',[{}, {'symptoms':[]},{'symptoms':[' ']},{'symptoms':['未知']},{'symptoms':['呼吸道感染']},{'symptoms':['咳嗽']*31},{'symptoms':[123]}])
def test_invalid(client,body):
    assert client.post('/api/infer',json=body).status_code==422

def test_privacy_history_delete(client):
    assert client.post('/api/infer',json={'symptoms':['咳嗽']}).json()['saved'] is False
    assert client.get('/api/history').json()['items']==[]
    r=client.post('/api/infer',json={'symptoms':['咳嗽'],'save_history':True}).json()
    assert client.get('/api/history').json()['items'][0]['id']==r['id']
    assert client.delete('/api/history/'+r['id']).status_code==204
    assert client.get('/api/history').json()['items']==[]
    assert client.delete('/api/history/'+r['id']).status_code==404

def test_limit_bounds(client):
    assert client.get('/api/history?limit=0').status_code==422
    assert client.get('/api/history?limit=101').status_code==422

def test_history_order_and_limit(client):
    a=client.post('/api/infer',json={'symptoms':['咳嗽'],'save_history':True}).json()
    b=client.post('/api/infer',json={'symptoms':['头痛'],'save_history':True}).json()
    assert client.get('/api/history?limit=1').json()['items'][0]['id']==b['id']
    assert a['id']!=b['id']
