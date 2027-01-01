select
    p.product_id,
    -- Two categories have no translation, so fall back to the Portuguese name.
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as category,
    p.product_photos_qty as photos_qty,
    p.product_weight_g as weight_g,
    p.product_length_cm as length_cm,
    p.product_height_cm as height_cm,
    p.product_width_cm as width_cm
from {{ latest_snapshot('products') }} as p
left join {{ latest_snapshot('category_translation') }} as t
    on p.product_category_name = t.product_category_name
