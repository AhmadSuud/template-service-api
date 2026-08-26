import asyncio
import json
import logging
import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from fastapi import status as http_status
from jose import JWTError, jwt
from confluent_kafka import Consumer, KafkaError
from config import Config

logger = logging.getLogger(__name__)
router = APIRouter()


def _validate_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
        return payload if payload.get("sub") else None
    except JWTError:
        return None


def _make_consumer(group_id: str) -> Consumer:
    return Consumer({
        'bootstrap.servers': Config.KAFKA_BOOTSTRAP_SERVERS,
        'group.id': group_id,
        'auto.offset.reset': 'latest',
        'enable.auto.commit': True,
    })


def _parse_kafka_message(raw_bytes: bytes) -> dict | None:
    try:
        raw = json.loads(raw_bytes.decode('utf-8'))
        return {
            "type": "notification",
            "data": {
                "id": raw.get("id", str(uuid.uuid4())),
                "channel": raw.get("channel", "sms"),
                "to": raw.get("to", raw.get("recipient", "")),
                "message": raw.get("message", raw.get("body", raw.get("content", ""))),
                "subject": raw.get("subject", ""),
                "from_name": raw.get("from_name", raw.get("sender", "")),
                "timestamp": raw.get("timestamp", raw.get("created_at", "")),
                "status": raw.get("status", "sent"),
            }
        }
    except Exception as e:
        logger.warning(f"Malformed Kafka message skipped: {e}")
        return None


@router.websocket("/ws/live-view")
async def live_view_ws(
    websocket: WebSocket,
    token: str = Query(default=""),
):
    payload = _validate_token(token) if token else None
    if not payload:
        await websocket.accept()
        await websocket.close(code=http_status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()

    group_id = f"live-view-{uuid.uuid4()}"
    consumer = _make_consumer(group_id)
    consumer.subscribe([Config.KAFKA_LIVE_VIEW_TOPIC])

    await websocket.send_json({"type": "connected", "message": "Subscribed to live notifications"})

    stop_event = asyncio.Event()

    async def kafka_loop():
        while not stop_event.is_set():
            msg = await asyncio.to_thread(consumer.poll, 1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    logger.error(f"Kafka error: {msg.error()}")
                continue
            event = _parse_kafka_message(msg.value())
            if event:
                try:
                    await websocket.send_json(event)
                except Exception:
                    stop_event.set()
                    break

    kafka_task = asyncio.create_task(kafka_loop())

    try:
        while True:
            text = await websocket.receive_text()
            try:
                msg = json.loads(text)
                if msg.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        pass
    finally:
        stop_event.set()
        kafka_task.cancel()
        try:
            await kafka_task
        except asyncio.CancelledError:
            pass
        await asyncio.to_thread(consumer.close)
        logger.info(f"WebSocket disconnected, consumer {group_id} closed")
