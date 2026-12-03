CREATE TABLE products (
 id INTEGER PRIMARY KEY AUTOINCREMENT, name VARCHAR(150) NOT NULL CHECK (TRIM(name) <> ''),
 size VARCHAR(12) NOT NULL CHECK (size IN ('XS','S','M','L','XL','XXL')),
 price_uah INTEGER NOT NULL CHECK (price_uah > 0),
 stock INTEGER NOT NULL CHECK (stock >= 0), UNIQUE(name,size)
);
CREATE TABLE customers (
 id INTEGER PRIMARY KEY AUTOINCREMENT, full_name VARCHAR(150) NOT NULL CHECK (TRIM(full_name) <> ''),
 email VARCHAR(150) NOT NULL UNIQUE CHECK (TRIM(email) <> '')
);
CREATE TABLE orders (
 id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
 status VARCHAR(16) NOT NULL CHECK (status IN ('New','Confirmed','Delivered','Cancelled')),
 address VARCHAR(200) NOT NULL CHECK (TRIM(address) <> '')
);
CREATE TABLE order_items (
 id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
 product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
 quantity INTEGER NOT NULL CHECK (quantity > 0),
 unit_price_uah INTEGER NOT NULL CHECK (unit_price_uah > 0), UNIQUE(order_id,product_id)
);
CREATE TABLE payments (
 id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
 amount_uah INTEGER NOT NULL CHECK (amount_uah > 0),
 method VARCHAR(16) NOT NULL CHECK (method IN ('Card','Cash')),
 status VARCHAR(16) NOT NULL CHECK (status IN ('Pending','Paid','Failed','Refunded'))
);
CREATE INDEX ix_orders_customer ON orders(customer_id);
CREATE INDEX ix_items_order ON order_items(order_id);
CREATE INDEX ix_items_product ON order_items(product_id);
CREATE INDEX ix_payments_order ON payments(order_id);
