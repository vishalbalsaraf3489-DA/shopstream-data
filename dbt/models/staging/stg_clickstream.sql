-- Delivery is at-least-once, so keep one copy of each event.
select *
from {{ source('events', 'clickstream') }}
qualify row_number() over (partition by event_id order by event_ts) = 1
