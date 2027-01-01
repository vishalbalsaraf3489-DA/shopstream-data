import json
from collections import defaultdict
from datetime import date, datetime

import pytest

from src.streaming.events import parse_event
from src.streaming.generate_events import BROWSING_SESSIONS_PER_ORDER, generate_day

DAY = date(2018, 8, 1)
ORDERS = [("order-1", datetime(2018, 8, 1, 10, 30), "customer-1", ["p1", "p2", "p1"])]
CATALOGUE = ["p1", "p2", "p3"]


def sessions():
    grouped = defaultdict(list)
    for event in generate_day(DAY, ORDERS, CATALOGUE):
        grouped[event["session_id"]].append(event)
    return list(grouped.values())


def test_same_day_gives_same_events():
    first = list(generate_day(DAY, ORDERS, CATALOGUE))
    assert first == list(generate_day(DAY, ORDERS, CATALOGUE))
    assert len({event["event_id"] for event in first}) == len(first)


def test_each_order_gets_one_purchase_session():
    assert len(sessions()) == 1 + BROWSING_SESSIONS_PER_ORDER
    bought = [s for s in sessions() if any(e["event_type"] == "purchase" for e in s)]
    assert len(bought) == 1
    assert [e["event_type"] for e in bought[0]] == [
        "page_view",
        *["product_view", "add_to_cart"] * 2,
        "checkout_start",
        "purchase",
    ]
    assert bought[0][-1]["order_id"] == "order-1"
    assert bought[0][-1]["event_ts"] == "2018-08-01T10:30:00"


def test_events_follow_the_contract_and_run_forward_in_time():
    for session in sessions():
        times = [parse_event(json.dumps(event).encode())["event_ts"] for event in session]
        assert times == sorted(times)


VALID = {
    "event_id": "e1",
    "event_type": "page_view",
    "event_ts": "2018-08-01T10:00:00",
    "session_id": "s1",
    "device": "mobile",
    "channel": "email",
}


def test_parse_event_ignores_unknown_fields():
    assert "new_field" not in parse_event(json.dumps({**VALID, "new_field": 1}).encode())


@pytest.mark.parametrize(
    "payload",
    [
        None,
        b"not json",
        b"\xff\xfe",
        b"[]",
        json.dumps({**VALID, "event_id": ""}).encode(),
        json.dumps({**VALID, "event_type": "teleport"}).encode(),
        json.dumps({**VALID, "event_type": "purchase"}).encode(),
        json.dumps({**VALID, "event_ts": "yesterday"}).encode(),
        json.dumps({**VALID, "event_ts": "2018-08-01T10:00:00+00:00"}).encode(),
        json.dumps({**VALID, "product_id": 7}).encode(),
    ],
)
def test_parse_event_rejects_broken_messages(payload):
    with pytest.raises(ValueError):
        parse_event(payload)
