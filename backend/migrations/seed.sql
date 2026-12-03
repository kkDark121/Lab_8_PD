INSERT INTO products(name,size,price_uah,stock) VALUES ('Базова футболка','S',599,8),('Базова футболка','M',599,0),('Світшот Classic','L',1199,4),('Джинси Straight','M',1499,6);
INSERT INTO customers(full_name,email) VALUES ('Анна Приклад','anna@example.test'),('Олег Приклад','oleg@example.test');
INSERT INTO orders(customer_id,status,address) VALUES ((SELECT id FROM customers WHERE email='anna@example.test'),'Confirmed','Навчальна адреса 1');
INSERT INTO order_items(order_id,product_id,quantity,unit_price_uah) VALUES ((SELECT MIN(id) FROM orders),(SELECT id FROM products WHERE name='Базова футболка' AND size='S'),1,599),((SELECT MIN(id) FROM orders),(SELECT id FROM products WHERE name='Світшот Classic' AND size='L'),1,1199);
INSERT INTO payments(order_id,amount_uah,method,status) VALUES ((SELECT MIN(id) FROM orders),1798,'Card','Paid');
