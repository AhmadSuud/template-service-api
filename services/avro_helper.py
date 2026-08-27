import json
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroDeserializer
from confluent_kafka.serialization import SerializationContext, MessageField
from config import Config

_deserializer: AvroDeserializer | None = None


def _get_deserializer() -> AvroDeserializer | None:
    global _deserializer
    if _deserializer is None and Config.KAFKA_SCHEMA_REGISTRY_URL:
        client = SchemaRegistryClient(Config.schema_registry_config())
        _deserializer = AvroDeserializer(client)
    return _deserializer


def deserialize_value(raw: bytes | None, topic: str):
    if not raw:
        return None
    deserializer = _get_deserializer()
    if deserializer:
        try:
            ctx = SerializationContext(topic, MessageField.VALUE)
            return deserializer(raw, ctx)
        except Exception:
            pass
    try:
        return json.loads(raw.decode('utf-8'))
    except Exception:
        return raw.decode('utf-8', errors='replace')
