import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from main import app
from auth import create_access_token

client = TestClient(app)


def _valid_token() -> str:
    return create_access_token({"sub": "maker1@example.com"})


def test_ws_rejects_missing_token():
    with client.websocket_connect("/api/v1/ws/live-view") as ws:
        # Server accepts then closes with 1008; receive_json raises WebSocketDisconnect
        with pytest.raises(Exception):
            ws.receive_json()


def test_ws_rejects_invalid_token():
    with client.websocket_connect("/api/v1/ws/live-view?token=bad.token.here") as ws:
        with pytest.raises(Exception):
            ws.receive_json()


def test_ws_accepts_valid_token_and_sends_connected():
    token = _valid_token()
    mock_consumer = MagicMock()
    mock_consumer.poll.return_value = None  # no kafka messages

    with patch("routers.live_view._make_consumer", return_value=mock_consumer):
        with client.websocket_connect(f"/api/v1/ws/live-view?token={token}") as ws:
            data = ws.receive_json()
            assert data["type"] == "connected"


def test_ws_responds_to_ping():
    token = _valid_token()
    mock_consumer = MagicMock()
    mock_consumer.poll.return_value = None

    with patch("routers.live_view._make_consumer", return_value=mock_consumer):
        with client.websocket_connect(f"/api/v1/ws/live-view?token={token}") as ws:
            ws.receive_json()  # consume "connected"
            ws.send_text('{"type":"ping"}')
            pong = ws.receive_json()
            assert pong["type"] == "pong"
