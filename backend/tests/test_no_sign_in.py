from fastapi.testclient import TestClient
import main


def test_books_and_study_endpoints_need_no_code_or_session(monkeypatch):
    monkeypatch.setattr(main.settings, 'require_sign_in', False)
    monkeypatch.setattr(main.settings, 'study_access_code', 'old-private-code')
    monkeypatch.setattr(main.settings, 'student_profiles_json', '[{"id":"old"}]')
    monkeypatch.setitem(main.state, 'status', 'ready')
    monkeypatch.setitem(main.state, 'catalog', [{'id': 'physics', 'status': 'ready', 'chapters': [], 'version': 'test'}])
    client = TestClient(main.app)
    assert client.get('/books').status_code == 200
    assert client.get('/chapters/physics').status_code == 200
    result = client.post('/ask', json={'book': 'physics', 'question': 'help'})
    assert result.status_code == 200
    assert result.json()['supported'] is False
