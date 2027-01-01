select customer_unique_id
from {{ ref('dim_customers') }}
where latitude not between -34 and 6 or longitude not between -74 and -28
