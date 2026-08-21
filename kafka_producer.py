import json
import logging
from confluent_kafka import Producer
from config import Config

logger = logging.getLogger(__name__)

class KafkaSyncProducer:
    def __init__(self):
        self.producer = Producer({'bootstrap.servers': Config.KAFKA_BOOTSTRAP_SERVERS})

    def send_template_update(self, event_type: str, template_id: str, data: dict = None):
        """Kirim event (CREATE/UPDATE/DELETE) ke ETL Engine"""
        payload = {
            "event_type": event_type,
            "template_id": template_id,
            "data": data or {}
        }
        
        # ETL Engine membutuhkan ID di dalam data
        if data and 'id' not in payload['data']:
            payload['data']['id'] = template_id

        try:
            # Kirim pesan ke antrean Kafka
            self.producer.produce(
                topic=Config.KAFKA_TEMPLATE_TOPIC,
                key=template_id,
                value=json.dumps(payload, default=str).encode('utf-8')
            )
            self.producer.flush(timeout=5)
            logger.info(f"Sinyal {event_type} terkirim ke Kafka untuk template {template_id}")
        except Exception as e:
            logger.error(f"Gagal mengirim sinyal ke Kafka: {e}")
            
    def send_retry_message(self, event_id: str, payload: dict):
        """Kirim ulang payload asli ke topik notification.3raw untuk di-retry"""
        try:
            self.producer.produce(
                topic=Config.KAFKA_RAW_TOPIC,
                key=event_id,
                value=json.dumps(payload, default=str).encode('utf-8')
            )
            self.producer.flush(timeout=5)
            logger.info(f"Sinyal RETRY terkirim ke Kafka untuk event {event_id}")
        except Exception as e:
            logger.error(f"Gagal mengirim sinyal RETRY ke Kafka: {e}")
            raise e
        
kafka_notifier = KafkaSyncProducer()