import json
import time
from config import Config

ENV_BROKER_ID = 'env-default'
_INTERNAL_PREFIXES = ('__', '_schemas', '_confluent')


def _is_internal(topic: str) -> bool:
    return any(topic.startswith(p) for p in _INTERNAL_PREFIXES)


class KafkaService:

    @staticmethod
    def get_brokers() -> list[dict]:
        servers = Config.KAFKA_BOOTSTRAP_SERVERS or ''
        if not servers:
            return []

        from confluent_kafka.admin import AdminClient

        start = time.monotonic()
        status = 'error'
        cluster_id = 'unknown'
        latency_ms = 0
        topic_count = 0

        try:
            admin = AdminClient({
                **Config.kafka_base_config(),
                'socket.timeout.ms': 5000,
                'api.version.request.timeout.ms': 5000,
                'request.timeout.ms': 5000,
            })
            metadata = admin.list_topics(timeout=5)
            latency_ms = int((time.monotonic() - start) * 1000)
            cluster_id = metadata.cluster_id or 'unknown'
            topic_count = len([t for t in metadata.topics if not _is_internal(t)])
            status = 'connected'
        except Exception:
            pass

        return [{
            'id': ENV_BROKER_ID,
            'name': 'BNI Kafka',
            'bootstrap_servers': servers,
            'status': status,
            'cluster_id': cluster_id,
            'latency_ms': latency_ms,
            'topic_count': topic_count,
            'security_protocol': Config.KAFKA_SECURITY_PROTOCOL,
        }]

    @staticmethod
    def get_topics(broker_id: str) -> list[dict]:
        servers = Config.KAFKA_BOOTSTRAP_SERVERS or ''
        from confluent_kafka.admin import AdminClient

        admin = AdminClient({
            **Config.kafka_base_config(),
            'socket.timeout.ms': 5000,
            'api.version.request.timeout.ms': 5000,
        })
        metadata = admin.list_topics(timeout=10)

        topics = []
        for name, topic_meta in metadata.topics.items():
            if _is_internal(name):
                continue
            first_partition = next(iter(topic_meta.partitions.values()), None)
            replication_factor = len(first_partition.replicas) if first_partition else 0
            topics.append({
                'name': name,
                'broker_id': broker_id,
                'partitions': len(topic_meta.partitions),
                'replication_factor': replication_factor,
                'status': 'error' if topic_meta.error else 'active',
            })
        return sorted(topics, key=lambda t: t['name'])

    @staticmethod
    def get_messages(topic: str, limit: int = 50, offset_reset: str = 'latest') -> list[dict]:
        servers = Config.KAFKA_BOOTSTRAP_SERVERS or ''
        from confluent_kafka import Consumer, TopicPartition

        consumer = Consumer({
            **Config.kafka_base_config(),
            'group.id': f'mgmt-ui-readonly-{int(time.time() * 1000)}',
            'auto.offset.reset': 'latest',
            'socket.timeout.ms': 5000,
            'enable.auto.commit': False,
            'fetch.wait.max.ms': 500,
        })

        try:
            meta = consumer.list_topics(topic, timeout=5)
            if topic not in meta.topics or meta.topics[topic].error:
                return []

            partition_ids = list(meta.topics[topic].partitions.keys())
            if not partition_ids:
                return []

            per_partition = max(1, (limit + len(partition_ids) - 1) // len(partition_ids))
            tps = []
            for pid in partition_ids:
                tp = TopicPartition(topic, pid)
                low, high = consumer.get_watermark_offsets(tp, timeout=3)
                if offset_reset == 'earliest':
                    tps.append(TopicPartition(topic, pid, low))
                else:
                    tps.append(TopicPartition(topic, pid, max(low, high - per_partition)))

            consumer.assign(tps)

            messages = []
            empty_count = 0
            deadline = time.monotonic() + 5

            while len(messages) < limit and time.monotonic() < deadline:
                msg = consumer.poll(0.5)
                if msg is None:
                    empty_count += 1
                    if empty_count >= 3:
                        break
                    continue
                if msg.error():
                    break
                empty_count = 0

                try:
                    value = json.loads(msg.value().decode('utf-8')) if msg.value() else None
                except Exception:
                    value = msg.value().decode('utf-8', errors='replace') if msg.value() else None

                try:
                    key = msg.key().decode('utf-8') if msg.key() else None
                except Exception:
                    key = None

                headers: dict = {}
                if msg.headers():
                    for k, v in msg.headers():
                        try:
                            headers[k] = v.decode('utf-8') if isinstance(v, bytes) else str(v)
                        except Exception:
                            pass

                _, ts_ms = msg.timestamp()
                messages.append({
                    'partition': msg.partition(),
                    'offset': msg.offset(),
                    'timestamp_ms': ts_ms,
                    'key': key,
                    'headers': headers,
                    'value': value,
                })

            return sorted(messages, key=lambda m: m['timestamp_ms'], reverse=True)
        finally:
            consumer.close()
