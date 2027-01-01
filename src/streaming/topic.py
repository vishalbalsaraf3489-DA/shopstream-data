"""Create the clickstream topic if it does not exist yet."""

from confluent_kafka import KafkaError, KafkaException
from confluent_kafka.admin import AdminClient, NewTopic

from src.common.config import kafka_bootstrap
from src.streaming.events import TOPIC


def ensure_topic() -> None:
    # Keep the client in a variable: the request is cancelled if it is garbage-collected.
    admin = AdminClient({"bootstrap.servers": kafka_bootstrap()})
    future = admin.create_topics([NewTopic(TOPIC, num_partitions=3, replication_factor=1)])[TOPIC]
    try:
        future.result(timeout=30)
    except KafkaException as error:
        if error.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
            raise
