from fastapi.testclient import TestClient
from main import app

client=TestClient(app)
def test_health(): assert client.get('/health').json()['status']=='ok'
def test_search(): assert client.get('/api/search',params={'q':'City Chemist'}).status_code==200
def test_interpret(): assert client.post('/api/interpret',json={'query':'I dey opposite the hospital'}).status_code==200

def test_feedback_learns_confirmed_alias():
    query='custom bamenda test phrase'
    response=client.post('/api/feedback',json={'query':query,'landmark_id':'BAM-0005','helpful':True})
    assert response.status_code==200
    search=client.get('/api/search',params={'q':query})
    assert search.status_code==200
    assert search.json()['candidates'][0]['landmark_id']=='BAM-0005'
