"""SS-4: generate clickstream events and publish them to Kafka (Redpanda).

    python -m src.streaming.generate_events [--start 2018-08-01] [--days 28]

Every real order in the date range gets a session that ends in its purchase. Browsing
sessions that never buy are added around them. The same dates always give the same events
and ids, so running it twice is safe: the warehouse removes repeats by event_id.
"""

import argparse
import json
import random
import uuid
from collections.abc import Iterator
from datetime import date, datetime, time, timedelta

from confluent_kafka import Producer

from src.common.config import connect_postgres, kafka_bootstrap
from src.streaming.events import TOPIC
from src.streaming.topic import ensure_topic

DEVICES = (("mobile", 60), ("desktop", 33), ("tablet", 7))
CHANNELS = (("organic", 35), ("paid_search", 25), ("social", 18), ("email", 12), ("direct", 10))
BROWSING_SESSIONS_PER_ORDER = 19

ORDERS_SQL = """
    select o.order_id, o.order_purchase_timestamp, c.customer_unique_id,
           array_agg(i.product_id order by i.order_item_id) as product_ids
    from shop.orders o
    join shop.customers c using (customer_id)
    join shop.order_items i using (order_id)
    where o.order_purchase_timestamp >= %s and o.order_purchase_timestamp < %s
    group by 1, 2, 3
    order by 2, 1
"""


def pick(rng: random.Random, weighted: tuple) -> str:
    names, weights = zip(*weighted, strict=True)
    return rng.choices(names, weights)[0]


def build_session(
    rng: random.Random, steps: list[tuple], end: datetime, customer: str | None
) -> list[dict]:
    """Turn (event_type, product_id, order_id) steps into timed events. The last is at `end`."""
    session_id = str(uuid.UUID(int=rng.getrandbits(128), version=4))
    device, channel = pick(rng, DEVICES), pick(rng, CHANNELS)
    events, moment = [], end
    for event_type, product_id, order_id in reversed(steps):
        events.append(
            {
                "event_id": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
                "event_type": event_type,
                "event_ts": moment.isoformat(),
                "session_id": session_id,
                "device": device,
                "channel": channel,
                "customer_unique_id": customer,
                "product_id": product_id,
                "order_id": order_id,
            }
        )
        moment -= timedelta(seconds=rng.randint(5, 120))
    return events[::-1]


def purchase_steps(products: list[str], order_id: str) -> list[tuple]:
    steps = [("page_view", None, None)]
    for product in dict.fromkeys(products):
        steps += [("product_view", product, None), ("add_to_cart", product, None)]
    return [*steps, ("checkout_start", None, None), ("purchase", None, order_id)]


def browsing_steps(rng: random.Random, catalogue: list[str]) -> list[tuple]:
    steps = [("page_view", None, None)]
    viewed = [rng.choice(catalogue) for _ in range(rng.choice((0, 1, 1, 2, 3)))]
    steps += [("product_view", product, None) for product in viewed]
    if viewed and rng.random() < 0.12:
        steps.append(("add_to_cart", viewed[-1], None))
        if rng.random() < 0.35:
            steps.append(("checkout_start", None, None))
    return steps


def generate_day(day: date, orders: list[tuple], catalogue: list[str]) -> Iterator[dict]:
    rng = random.Random(f"shopstream-{day.isoformat()}")
    for order_id, purchased_at, customer, products in orders:
        yield from build_session(rng, purchase_steps(products, order_id), purchased_at, customer)
        for _ in range(BROWSING_SESSIONS_PER_ORDER):
            end = datetime.combine(day, time()) + timedelta(seconds=rng.randrange(86_400))
            yield from build_session(rng, browsing_steps(rng, catalogue), end, None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", type=date.fromisoformat, default=date(2018, 8, 1))
    parser.add_argument("--days", type=int, default=28)
    args = parser.parse_args()

    ensure_topic()
    failures = []

    def on_delivery(error, _message) -> None:
        if error:
            failures.append(error)

    producer = Producer(
        {
            "bootstrap.servers": kafka_bootstrap(),
            "enable.idempotence": True,
            "linger.ms": 50,
            "compression.type": "zstd",
            "message.timeout.ms": 30_000,
        }
    )
    total = 0
    with connect_postgres() as conn:
        catalogue = [
            row[0]
            for row in conn.execute("select product_id from shop.products order by 1").fetchall()
        ]
        for offset in range(args.days):
            day = args.start + timedelta(days=offset)
            orders = conn.execute(ORDERS_SQL, (day, day + timedelta(days=1))).fetchall()
            for event in generate_day(day, orders, catalogue):
                while True:
                    try:
                        producer.produce(
                            TOPIC,
                            key=event["session_id"],  # keeps each session in one partition
                            value=json.dumps(event),
                            on_delivery=on_delivery,
                        )
                        break
                    except BufferError:
                        producer.poll(0.5)
                total += 1
                producer.poll(0)
    unsent = producer.flush(60)
    if failures or unsent:
        detail = f" First error: {failures[0]}" if failures else ""
        raise SystemExit(f"{len(failures)} events failed and {unsent} were not sent.{detail}")
    print(f"Published {total:,} events for {args.days} days from {args.start} to {TOPIC}.")


if __name__ == "__main__":
    main()
