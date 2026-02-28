import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine, SessionLocal

@pytest.fixture(scope="module")
def client():
    # Создаем таблицы перед тестами
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    # Удаляем таблицы после тестов (опционально для SQLite)
    Base.metadata.drop_all(bind=engine)

def test_create_request(client):
    # Исправленный путь: /request/new вместо /submit-request
    response = client.post("/request/new", data={
        "clientName": "Test Client",
        "phone": "12345",
        "address": "Test St",
        "problemText": "Broken sink"
    }, follow_redirects=True)
    
    assert response.status_code == 200
    # Проверяем, что на странице отобразился текст об успехе (из нашего шаблона)
    assert "Заявка успешно создана" in response.text or "Заявка принята" in response.text

def test_race_condition_protection(client):
    # 1. Создаем новую заявку (ID будет 1, так как база чистая в фикстуре)
    client.post("/request/new", data={
        "clientName": "Race Test", 
        "phone": "000", 
        "address": "Addr", 
        "problemText": "Problem"
    })
    
    # 2. Назначаем мастера (ID 2 - Петр, создается в startup)
    # Путь: /api/requests/{id}/assign
    client.post("/api/requests/1/assign", data={"master_id": 2})
    
    # 3. Эмулируем два одновременных запроса через API эндпоинт для JSON
    # Путь: /api/requests/1/take?user_id=2
    res1 = client.post("/api/requests/1/take?user_id=2")
    res2 = client.post("/api/requests/1/take?user_id=2")
    
    # Проверяем логику атомарности:
    # Один должен вернуть 200, другой 409
    status_codes = [res1.status_code, res2.status_code]
    
    assert 200 in status_codes, "Один из запросов должен был пройти успешно"
    assert 409 in status_codes, "Второй запрос должен был вернуть конфликт (409)"