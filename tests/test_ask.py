from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test1():
    response = client.post(
        "/ask/", 
        json = {
            "question" : "How many leave days?",
            "user_id" : "user_123"
        })
    assert response.status_code == 200