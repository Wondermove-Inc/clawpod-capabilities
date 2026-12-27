CREATE TABLE shop."Order Item" (order_id bigint NOT NULL, line_no integer, price numeric(10,2), CONSTRAINT pk PRIMARY KEY (order_id, line_no));
CREATE TABLE shop.orders (
    id bigint GENERATED ALWAYS AS IDENTITY,
    status character varying(20) DEFAULT 'new'::character varying NOT NULL,
    made timestamp with time zone DEFAULT now(), tags text[]
);
ALTER TABLE ONLY shop.orders ADD CONSTRAINT orders_pkey PRIMARY KEY (id);
ALTER TABLE ONLY shop."Order Item"
    ADD CONSTRAINT fk FOREIGN KEY (order_id) REFERENCES shop.orders(id);
ALTER TABLE shop.orders ADD COLUMN coupon_id bigint;
CREATE UNLOGGED TABLE shop.coupon (id bigint primary key, code text);
ALTER TABLE shop.orders ADD FOREIGN KEY (coupon_id) REFERENCES shop.coupon(id);
CREATE UNIQUE INDEX one_coupon ON shop.orders (coupon_id);
CREATE TABLE audit.orders (id bigint primary key references shop.orders(id), note text);
COMMENT ON COLUMN shop.orders.status IS '상태; 세미콜론';
