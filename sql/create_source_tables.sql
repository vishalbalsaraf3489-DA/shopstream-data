-- ShopStream source schema. Parents come before the tables that reference them.
create schema if not exists shop;

create table if not exists shop.customers(
    customer_id text primary key,
    customer_unique_id text not null,
    customer_zip_code_prefix text,
    customer_city text,
    customer_state text
);

-- No key: the source holds many points per zip code, including exact duplicates.
create table if not exists shop.geolocation(
    geolocation_zip_code_prefix text,
    geolocation_lat double precision,
    geolocation_lng double precision,
    geolocation_city text,
    geolocation_state text
);

create table if not exists shop.sellers(
    seller_id text primary key,
    seller_zip_code_prefix text,
    seller_city text,
    seller_state text
);

create table if not exists shop.category_translation(
    product_category_name text primary key,
    product_category_name_english text not null
);

-- "lenght" is the spelling used by the source files.
-- No foreign key to category_translation: two categories have no translation.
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

create table if not exists shop.orders(
    order_id text primary key,
    customer_id text not null,
    order_status text not null,
    order_purchase_timestamp timestamp not null,
    order_approved_at timestamp,
    order_delivered_carrier_date timestamp,
    order_delivered_customer_date timestamp,
    order_estimated_delivery_date timestamp,

    constraint fk_customers foreign key (customer_id) references shop.customers(customer_id)
);

-- order_item_id is the line number inside an order (1, 2, 3...), so the key needs both columns.
create table if not exists shop.order_items(
    order_id text not null,
    order_item_id integer not null,
    product_id text not null,
    seller_id text not null,
    shipping_limit_date timestamp,
    price numeric(12, 2) not null,
    freight_value numeric(12, 2) not null,

    primary key (order_id, order_item_id),
    constraint fk_orders foreign key (order_id) references shop.orders(order_id),
    constraint fk_products foreign key (product_id) references shop.products(product_id),
    constraint fk_sellers foreign key (seller_id) references shop.sellers(seller_id)
);

create table if not exists shop.order_payments(
    order_id text not null,
    payment_sequential integer not null,
    payment_type text,
    payment_installments integer,
    payment_value numeric(12, 2) not null,

    primary key (order_id, payment_sequential),
    constraint fk_orders foreign key (order_id) references shop.orders(order_id)
);

-- One review can cover several orders, so review_id alone is not unique.
create table if not exists shop.order_reviews(
    review_id text not null,
    order_id text not null,
    review_score integer,
    review_comment_title text,
    review_comment_message text,
    review_creation_date timestamp,
    review_answer_timestamp timestamp,

    primary key (review_id, order_id),
    constraint fk_orders foreign key (order_id) references shop.orders(order_id)
);
