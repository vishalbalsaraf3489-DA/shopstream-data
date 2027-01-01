-- One row per order: the most recently answered review.
select
    order_id,
    review_id,
    review_score,
    nullif(trim(review_comment_title), '') as comment_title,
    nullif(trim(review_comment_message), '') as comment_message,
    review_creation_date as created_at,
    review_answer_timestamp as answered_at
from {{ latest_snapshot('order_reviews') }}
qualify row_number() over (
    partition by order_id order by review_answer_timestamp desc, review_id
) = 1
