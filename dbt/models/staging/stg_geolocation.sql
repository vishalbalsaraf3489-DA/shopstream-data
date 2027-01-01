-- One point per zip prefix: the median of its points that fall inside Brazil.
select
    geolocation_zip_code_prefix as zip_code_prefix,
    median(geolocation_lat) as latitude,
    median(geolocation_lng) as longitude
from {{ latest_snapshot('geolocation') }}
where geolocation_lat between -34 and 6
    and geolocation_lng between -74 and -28
group by 1
