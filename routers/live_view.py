import asyncio
import json
import logging
import threading
import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from fastapi import status as http_status
from jose import JWTError, jwt
from confluent_kafka import Consumer, KafkaError
from config import Config
from services.avro_helper import deserialize_value

logger = logging.getLogger(__name__)
router = APIRouter()

_CHANNEL_CONFIG: dict[str, dict] = {
    'email': {'topic': lambda: Config.KAFKA_LIVE_TOPIC_EMAIL, 'group_id': 'live-view-email5'},
    'wa':    {'topic': lambda: Config.KAFKA_LIVE_TOPIC_WA,    'group_id': 'live-view-wa4'},
    'sms':   {'topic': lambda: Config.KAFKA_LIVE_TOPIC_SMS,   'group_id': 'live-view-sms4'},
}


def _validate_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
        return payload if payload.get("sub") else None
    except JWTError:
        return None


def _parse_kafka_message(raw_bytes: bytes, channel: str, kafka_ts_ms: int | None = None, topic: str = '') -> dict | None:
    import re
    from datetime import datetime, timezone
    try:
        raw = deserialize_value(raw_bytes, topic) or {}
        event_id     = raw.get("event_id", str(uuid.uuid4()))
        sender       = raw.get("sender", raw.get("from_name", ""))
        receiver     = raw.get("receiver", raw.get("to", raw.get("recipient", "")))
        body         = raw.get("body", raw.get("message", raw.get("content", "")))
        payload_dict = raw.get("payload") or {}
        preview      = re.sub(r'<[^>]+>', ' ', body).strip()[:200] if body else ""

        # Timestamp priority: explicit field > TS_KAF in payload > TS_SRC > Kafka msg metadata
        ts_payload = payload_dict.get("TS_KAF") or payload_dict.get("TS_SRC") or ""
        ts = (
            raw.get("timestamp")
            or raw.get("created_at")
            or (ts_payload.replace(' ', 'T') if ts_payload else None)
            or (datetime.fromtimestamp(kafka_ts_ms / 1000, tz=timezone.utc).isoformat()
                if kafka_ts_ms and kafka_ts_ms > 0 else "")
        )

        return {
            "type": "notification",
            "data": {
                "id": event_id,
                "channel": raw.get("channel", channel),
                "event_id": event_id,
                "template_id": raw.get("template_id", ""),
                "sender": sender,
                "receiver": receiver,
                "to": receiver,
                "from_name": sender,
                "subject": raw.get("subject", ""),
                "body": body,
                "message": preview,
                "timestamp": ts,
                "status": raw.get("status", "sent"),
                "payload": raw.get("payload"),
            }
        }
    except Exception as e:
        logger.warning(f"Malformed Kafka message skipped: {e}")
        return None


@router.websocket("/ws/live-view")
async def live_view_ws(
    websocket: WebSocket,
    token: str = Query(default=""),
    channel: str = Query(default="email"),
):
    if channel not in _CHANNEL_CONFIG:
        await websocket.accept()
        await websocket.close(code=http_status.WS_1008_POLICY_VIOLATION)
        return

    payload = _validate_token(token) if token else None
    if not payload:
        await websocket.accept()
        await websocket.close(code=http_status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()

    cfg = _CHANNEL_CONFIG[channel]
    topic = cfg['topic']()
    group_id = cfg['group_id']
    logger.info(f"Live-view WS opened: channel={channel} topic={topic} group={group_id}")

    # Queue for passing events from kafka thread → asyncio send loop
    event_queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=500)
    kill_event = threading.Event()
    loop = asyncio.get_event_loop()

    def kafka_thread() -> None:
        """
        Single thread owns the Consumer for its entire lifetime (poll + close).
        confluent-kafka Consumer is NOT thread-safe — never share across threads.
        """
        consumer = Consumer({
            **Config.kafka_base_config(),
            'group.id': group_id,
            'auto.offset.reset': 'earliest',
            'enable.auto.commit': True,
        })
        consumer.subscribe([topic])
        try:
            while not kill_event.is_set():
                msg = consumer.poll(0.5)
                if msg is None:
                    continue
                if msg.error():
                    if msg.error().code() != KafkaError._PARTITION_EOF:
                        logger.error(f"Kafka error: {msg.error()}")
                    continue
                ts_type, ts_ms = msg.timestamp()
                kafka_ts = ts_ms if ts_ms and ts_ms > 0 else None
                event = _parse_kafka_message(msg.value(), channel, kafka_ts, topic)
                if event:
                    # Hand off to asyncio safely; skip if queue full (backpressure)
                    try:
                        loop.call_soon_threadsafe(event_queue.put_nowait, event)
                    except asyncio.QueueFull:
                        pass
        finally:
            consumer.close()
            logger.info(f"Kafka consumer closed: channel={channel} group={group_id}")

    thread = threading.Thread(target=kafka_thread, daemon=True)
    thread.start()

    await websocket.send_json({"type": "connected", "message": f"Subscribed to {topic}"})

    async def send_loop() -> None:
        while True:
            event = await event_queue.get()
            try:
                await websocket.send_json(event)
            except Exception:
                break

    send_task = asyncio.create_task(send_loop())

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
        kill_event.set()          # signal kafka_thread to exit its poll loop
        send_task.cancel()
        try:
            await send_task
        except asyncio.CancelledError:
            pass
        # Wait for thread to finish (consumer.close() completes inside the thread)
        # timeout=3s so we never block the event loop indefinitely
        await asyncio.to_thread(thread.join, 3.0)
        logger.info(f"Live-view WS closed: channel={channel} group={group_id}")
