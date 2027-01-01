"""The clickstream event contract, shared by the producer and the consumer."""

import json
from datetime import datetime

import pyarrow as pa

TOPIC = "shop.clickstream"
EVENT_TYPES = ("page_view", "product_view", "add_to_cart", "checkout_start", "purchase")
REQUIRED = ("event_id", "event_type", "event_ts", "session_id", "device", "channel")
OPTIONAL = ("customer_unique_id", "product_id", "order_id")

ARROW_SCHEMA = pa.schema(
    [
        ("event_id", pa.string()),
        ("event_type", pa.string()),
        ("event_ts", pa.timestamp("us")),
        ("session_id", pa.string()),
        ("device", pa.string()),
        ("channel", pa.string()),
        ("customer_unique_id", pa.string()),
        ("product_id", pa.string()),
        ("order_id", pa.string()),
    ]
)


def parse_event(payload: bytes | None) -> dict:
    """Decode and validate one message. Raises ValueError when it breaks the contract."""
    try:
        event = json.loads(payload or b"")
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"not valid JSON: {error}") from error
    if not isinstance(event, dict):
        raise ValueError("event is not a JSON object")
    for field in REQUIRED:
        if not isinstance(event.get(field), str) or not event[field]:
            raise ValueError(f"missing or non-text field: {field}")
    for field in OPTIONAL:
        if not isinstance(event.get(field), str | None):
            raise ValueError(f"non-text field: {field}")
    if event["event_type"] not in EVENT_TYPES:
        raise ValueError(f"unknown event_type: {event['event_type']}")
    if event["event_type"] == "purchase" and not event.get("order_id"):
        raise ValueError("purchase without order_id")
    timestamp = datetime.fromisoformat(event["event_ts"])
    if timestamp.tzinfo is not None:
        raise ValueError("event_ts must be local shop time, without a timezone")
    return {**{name: event.get(name) for name in ARROW_SCHEMA.names}, "event_ts": timestamp}
