import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    API_PORT = int(os.getenv('API_PORT', 8123))
    API_HOST = os.getenv('API_HOST', '0.0.0.0')
    
    DB_HOST = os.getenv('DB_HOST')
    DB_PORT = os.getenv('DB_PORT')
    DB_NAME = os.getenv('DB_NAME')
    DB_USER = os.getenv('DB_USER')
    DB_PASSWORD = os.getenv('DB_PASSWORD')
    
    KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS')
    KAFKA_SECURITY_PROTOCOL = os.getenv('KAFKA_SECURITY_PROTOCOL', 'PLAINTEXT')
    KAFKA_SSL_CA_LOCATION = os.getenv('KAFKA_SSL_CA_LOCATION', '')
    KAFKA_SCHEMA_REGISTRY_URL = os.getenv('KAFKA_SCHEMA_REGISTRY_URL', '')
    KAFKA_TEMPLATE_TOPIC = os.getenv('KAFKA_TEMPLATE_TOPIC', 'templates.raw')
    KAFKA_RAW_TOPIC = os.getenv('KAFKA_RAW_TOPIC', 'notification.3raw')
    KAFKA_LIVE_TOPIC_EMAIL = os.getenv('KAFKA_LIVE_TOPIC_EMAIL', 'notification.email')
    KAFKA_LIVE_TOPIC_WA = os.getenv('KAFKA_LIVE_TOPIC_WA', 'notification.wa')
    KAFKA_LIVE_TOPIC_SMS = os.getenv('KAFKA_LIVE_TOPIC_SMS', 'notification.sms')

    @classmethod
    def schema_registry_config(cls) -> dict:
        cfg = {'url': cls.KAFKA_SCHEMA_REGISTRY_URL}
        if cls.KAFKA_SSL_CA_LOCATION:
            cfg['ssl.ca.location'] = cls.KAFKA_SSL_CA_LOCATION
        return cfg

    @classmethod
    def kafka_base_config(cls) -> dict:
        cfg = {'bootstrap.servers': cls.KAFKA_BOOTSTRAP_SERVERS or ''}
        if cls.KAFKA_SECURITY_PROTOCOL and cls.KAFKA_SECURITY_PROTOCOL != 'PLAINTEXT':
            cfg['security.protocol'] = cls.KAFKA_SECURITY_PROTOCOL
        if cls.KAFKA_SSL_CA_LOCATION:
            cfg['ssl.ca.location'] = cls.KAFKA_SSL_CA_LOCATION
        return cfg

    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'change-me-in-production-use-32-char-min')
    JWT_ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
    JWT_EXPIRE_HOURS = int(os.getenv('JWT_EXPIRE_HOURS', 8))

    PORTAINER_URL = os.getenv('PORTAINER_URL', '')
    PORTAINER_TOKEN = os.getenv('PORTAINER_TOKEN', '')

    @classmethod
    def get_db_connection_string(cls):
        return f"host={cls.DB_HOST} port={cls.DB_PORT} dbname={cls.DB_NAME} user={cls.DB_USER} password={cls.DB_PASSWORD}"