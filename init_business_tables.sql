-- Optional SQL script to create example business tables
-- Run this after creating the database and before seeding

-- Customers table
CREATE TABLE IF NOT EXISTS customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products table
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    stock INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Orders table
CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    total_price DECIMAL(10, 2) NOT NULL,
    order_date DATE NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Insert sample data
INSERT INTO customers (name, email, phone, address) VALUES
('John Doe', 'john@example.com', '555-0101', '123 Main St, City, State 12345'),
('Jane Smith', 'jane@example.com', '555-0102', '456 Oak Ave, City, State 12345'),
('Bob Johnson', 'bob@example.com', '555-0103', '789 Pine Rd, City, State 12345');

INSERT INTO products (name, description, price, stock) VALUES
('Widget A', 'High-quality widget for everyday use', 29.99, 100),
('Widget B', 'Premium widget with advanced features', 49.99, 50),
('Widget C', 'Basic widget for budget-conscious users', 19.99, 200);

INSERT INTO orders (customer_id, product_id, quantity, total_price, order_date, status) VALUES
(1, 1, 2, 59.98, '2024-01-15', 'completed'),
(1, 2, 1, 49.99, '2024-01-20', 'pending'),
(2, 3, 5, 99.95, '2024-01-18', 'completed'),
(3, 1, 1, 29.99, '2024-01-22', 'pending');

