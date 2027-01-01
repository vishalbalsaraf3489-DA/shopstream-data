"""Move new clickstream events from Kafka (Redpanda) to the lake, then stop.

    python -m src.streaming.consume_to_lake

Offsets are committed only after the files are stored, so a crash can repeat events but not
lose them. The warehouse removes repeats by event_id. Messages that break the event contract
go to quarantine/clickstream/ with the reason, so one bad message cannot block the rest.
"""

from collections import defaultdict
from datetime import UTC, datetime

import pyarrow as pa
from confluent_kafka import Consumer, KafkaException, TopicPartition

from src.common.config import kafka_bootstrap, lake_client
from src.common.lake import write_parquet
from src.streaming.events import ARROW_SCHEMA, TOPIC, parse_event
from src.streaming.topic import ensure_topic

GROUP_ID = "lake-writer"
BATCH_MESSAGES = 50_000
IDLE_LIMIT_SECONDS = 30
QUARANTINE_SCHEMA = pa.schema(
    [("offset", pa.int64()), ("reason", pa.string()), ("payload", pa.binary())]
)


def split_messages(messages: list) -> tuple[list[dict], list[dict]]:
    """Separate valid events from messages that break the contract."""
    good, bad = [], []
    for message in messages:
        try:
            good.append(parse_event(message.value()))
        except ValueError as error:
            bad.append(
                {"offset": message.offset(), "reason": str(error), "payload": message.value()}
            )
    return good, bad


def store(client, messages: list) -> tuple[int, int]:
    by_partition = defaultdict(list)
    for message in messages:
        by_partition[message.partition()].append(message)
    today = datetime.now(UTC).date()
    stored = rejected = 0
    for partition, items in by_partition.items():
        good, bad = split_messages(items)
        name = f"ingest_date={today}/p{partition}-{items[0].offset():012d}.parquet"
        if good:
            table = pa.Table.from_pylist(good, schema=ARROW_SCHEMA)
            write_parquet(client, table, f"raw/clickstream/{name}")
        if bad:
            table = pa.Table.from_pylist(bad, schema=QUARANTINE_SCHEMA)
            write_parquet(client, table, f"quarantine/clickstream/{name}")
        stored += len(good)
        rejected += len(bad)
    return stored, rejected


def main() -> None:
    client = lake_client()
    ensure_topic()
    # An empty file with the right columns lets dbt run before the first event arrives.
    write_parquet(client, ARROW_SCHEMA.empty_table(), "raw/clickstream/_schema/empty.parquet")

    consumer = Consumer(
        {
            "bootstrap.servers": kafka_bootstrap(),
            "group.id": GROUP_ID,
            "enable.auto.commit": False,
            "auto.offset.reset": "earliest",
        }
    )
    try:
        # Fix the end point now, so the run finishes even if events keep arriving.
        partitions = consumer.list_topics(TOPIC, timeout=30).topics[TOPIC].partitions
        committed = consumer.committed([TopicPartition(TOPIC, p) for p in partitions], timeout=30)
        remaining, assignment = {}, []
        for item in committed:
            low, high = consumer.get_watermark_offsets(item, timeout=30)
            # Start at the oldest event if nothing was committed (negative offset), or if the
            # topic was recreated and the committed offset no longer exists.
            start = item.offset if low <= item.offset <= high else low
            if start < high:
                remaining[item.partition] = high
                assignment.append(TopicPartition(TOPIC, item.partition, start))
        if assignment:
            consumer.assign(assignment)

        total = rejected = 0
        idle = 0
        while remaining:
            messages = consumer.consume(BATCH_MESSAGES, timeout=5)
            for message in messages:
                if message.error():
                    raise KafkaException(message.error())
            if messages:
                idle = 0
                good, bad = store(client, messages)
                total, rejected = total + good, rejected + bad
                consumer.commit(
                    offsets=[
                        TopicPartition(TOPIC, p, offset + 1)
                        for p, offset in {m.partition(): m.offset() for m in messages}.items()
                    ],
                    asynchronous=False,
                )
            else:
                idle += 5
            for position in consumer.position([TopicPartition(TOPIC, p) for p in remaining]):
                if position.offset >= remaining[position.partition]:
                    del remaining[position.partition]
            if remaining and idle >= IDLE_LIMIT_SECONDS:
                raise SystemExit(f"No messages for {idle}s with partitions {remaining} unfinished.")
    finally:
        consumer.close()
    print(f"Stored {total:,} events, quarantined {rejected:,}.")


if __name__ == "__main__":
    main()
