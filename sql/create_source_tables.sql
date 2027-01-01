create schema if not exists shop;

create table if not exists shop.customers(
    customer_id text primary key,
    customer_unique_id text not null,
    customer_zip_code_prefix text,
    customer_city text,
    customer_state text
);

create table if not exists shop.geolocation(
    geolocation_zip_code_prefix text,
    geolocation_lat double precision,
    geolocation_lng double precision,
    geolocation_city text,
    geolocation_state text
);

create table if not exists shop.orders(
    order_id text primary key,
    customer_id text not null,
    order_status text,
    order_purchase_timestamp timestamp,
    order_approved_at timestamp,
    order_delivered_carrier_date timestamp,
    order_delivered_customer_date timestamp,
    order_estimated_delivery_date timestamp,

    Constraint fk_customers foreign key (customer_id) references shop.customers(customer_id)
);

create table if not exists shop.order_items(
    order_item_id text primary key,
    order_id text not null,
    product_id text not null,
    seller_id text not null,
    shipping_limit_date timestamp,
    price integer not null,

    Constraint fk_orders foreign key (order_id) references shop.orders(order_id),
    Constraint fk_products foreign key (product_id) references shop.products(product_id),
    Constraint fk_sellers foreign key (seller_id) references shop.sellers(seller_id)
);

create table if not exists shop.order_payments(
    order_id text not null,
    payment_sequential integer,
    payment_type text,
    payment_installments integer,
    payment_value double precision not null,

    Constraint fk_orders foreign key (order_id) references shop.orders(order_id)
);

create table if not exists shop.order_reviews(
    review_id text primary key,
    order_id text not null,
    review_score integer,
    review_comment_title text,
    review_comment_message text,
    review_creation_date timestamp,
    review_answer_timestamp timestamp,

    Constraint fk_orders foreign key (order_id) references shop.orders(order_id)
);

create table if not exists shop.products(
    product_id text primary key,
    product_category_name text,
    product_name_lenght integer,
    product_description_lenght integer,
    product_photos_qty integer,
    product_weight_g integer,
    product_length_cm integer,
    product_height_cm integer,
    product_width_cm integer
);

create table if not exists shop.sellers(
    seller_id text primary key,
    seller_zip_code_prefix text,
    seller_city text,
    seller_state text
);

create table if not exists shop.category_translation(
    product_category_name text,
    product_category_name_english text
);