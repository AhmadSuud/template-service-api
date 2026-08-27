from fastapi import APIRouter, HTTPException, Depends, Query
from services.kafka_service import KafkaService, ENV_BROKER_ID
from casbin_enforcer import require_permission

router = APIRouter()


@router.get("/kafka/brokers")
def get_brokers(
    _user=Depends(require_permission('/api/v1/kafka/brokers', 'GET'))
):
    try:
        return KafkaService.get_brokers()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/kafka/brokers/{broker_id}/topics")
def get_topics(
    broker_id: str,
    _user=Depends(require_permission('/api/v1/kafka/brokers/*', 'GET'))
):
    if broker_id != ENV_BROKER_ID:
        raise HTTPException(status_code=404, detail="Broker not found")
    try:
        return KafkaService.get_topics(broker_id)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach broker: {e}")


@router.get("/kafka/topics/messages")
def get_messages(
    topic: str = Query(..., description="Topic name"),
    limit: int = Query(default=50, ge=1, le=100),
    offset_reset: str = Query(default='latest', pattern='^(earliest|latest)$'),
    _user=Depends(require_permission('/api/v1/kafka/topics/messages', 'GET'))
):
    try:
        return KafkaService.get_messages(topic, limit, offset_reset)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Cannot fetch messages: {e}")
