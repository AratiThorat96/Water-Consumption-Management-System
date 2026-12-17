-- =====================================================================
--  WATER CONSUMPTION MANAGEMENT SYSTEM  -  database.sql
--  MySQL 8.0.16+ required (CHECK constraints are enforced from 8.0.16)
--
--  HOW TO RUN: open this file in MySQL Workbench and click the
--  lightning-bolt icon (Execute All).
--
--  WARNING: this script DROPS and re-creates the three tables, so it
--  can be run again and again, but it ERASES existing data in them.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS water_db;
USE water_db;
SELECT DATABASE();

-- Drop child tables first, parent tables last (foreign keys!)
DROP TABLE IF EXISTS meter_readings;
DROP TABLE IF EXISTS connections;
DROP TABLE IF EXISTS consumers;

-- ---------------------------------------------------------------------
-- TABLE 1: consumers
-- ---------------------------------------------------------------------
CREATE TABLE consumers (
    consumer_id       INT           PRIMARY KEY AUTO_INCREMENT,
    name              VARCHAR(100)  NOT NULL,
    phone             VARCHAR(15)   NOT NULL UNIQUE,
    email             VARCHAR(100),
    address           VARCHAR(200)  NOT NULL,
    city              VARCHAR(50)   NOT NULL,
    registration_date DATE          NOT NULL
);

-- ---------------------------------------------------------------------
-- TABLE 2: connections   (one consumer -> many connections)
-- ---------------------------------------------------------------------
CREATE TABLE connections (
    connection_id   INT          PRIMARY KEY AUTO_INCREMENT,
    consumer_id     INT          NOT NULL,
    connection_type VARCHAR(30)  NOT NULL,
    connection_date DATE         NOT NULL,
    status          VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE',
    FOREIGN KEY (consumer_id) REFERENCES consumers(consumer_id),
    CHECK (connection_type IN ('DOMESTIC', 'COMMERCIAL')),
    CHECK (status IN ('ACTIVE', 'INACTIVE'))
);

-- ---------------------------------------------------------------------
-- TABLE 3: meter_readings   (one connection -> many readings)
-- "consumption" is calculated automatically by MySQL:
--     consumption = current_reading - previous_reading
-- ---------------------------------------------------------------------
CREATE TABLE meter_readings (
    reading_id       INT            PRIMARY KEY AUTO_INCREMENT,
    connection_id    INT            NOT NULL,
    previous_reading DECIMAL(10,2)  NOT NULL,
    current_reading  DECIMAL(10,2)  NOT NULL,
    reading_date     DATE           NOT NULL,
    consumption      DECIMAL(10,2)
        GENERATED ALWAYS AS (current_reading - previous_reading) STORED,
    FOREIGN KEY (connection_id) REFERENCES connections(connection_id),
    CHECK (previous_reading >= 0),
    CHECK (current_reading >= previous_reading)
);

-- ---------------------------------------------------------------------
-- SAMPLE DATA
-- ---------------------------------------------------------------------
INSERT INTO consumers
    (name, phone, email, address, city, registration_date)
VALUES
    ('Rahul Sharma', '9876543210', 'rahul@gmail.com', 'Salt Lake', 'Kolkata', '2026-01-10'),
    ('Priya Das',    '9876543211', 'priya@gmail.com',  'New Town',  'Kolkata', '2026-01-12'),
    ('Amit Roy',     '9876543212', 'amit@gmail.com',   'Howrah',    'Howrah',  '2026-01-15'),
    ('Sneha Ghosh',  '9876543213', 'sneha@gmail.com',  'Dumdum',    'Kolkata', '2026-01-20'),
    ('Suman Paul',   '9876543214', 'suman@gmail.com',  'Barasat',   'Barasat', '2026-01-25'),
    -- Arjun has NO connection yet (shows the difference between INNER and LEFT JOIN)
    ('Arjun Sen',    '9876543215', 'arjun@gmail.com',  'Rajarhat',  'Kolkata', '2026-02-05');

INSERT INTO connections
    (consumer_id, connection_type, connection_date, status)
VALUES
    (1, 'DOMESTIC',   '2026-01-10', 'ACTIVE'),
    (2, 'DOMESTIC',   '2026-01-12', 'ACTIVE'),
    (3, 'COMMERCIAL', '2026-01-15', 'ACTIVE'),
    (4, 'DOMESTIC',   '2026-01-20', 'INACTIVE'),
    (5, 'COMMERCIAL', '2026-01-25', 'ACTIVE'),
    (1, 'COMMERCIAL', '2026-02-01', 'ACTIVE');   -- Rahul has two connections

-- Monthly readings (each month starts where the last month ended)
INSERT INTO meter_readings
    (connection_id, previous_reading, current_reading, reading_date)
VALUES
    (1, 1000, 1100, '2026-02-28'),
    (2, 2000, 2150, '2026-02-28'),
    (3, 3000, 3250, '2026-02-28'),
    (4, 4000, 4060, '2026-02-28'),
    (5, 5000, 5200, '2026-02-28'),
    (1, 1100, 1185, '2026-03-31'),
    (2, 2150, 2310, '2026-03-31'),
    (3, 3250, 3540, '2026-03-31'),
    (5, 5200, 5430, '2026-03-31'),
    (6,  500,  620, '2026-03-31'),
    (1, 1185, 1290, '2026-04-30'),
    (2, 2310, 2455, '2026-04-30'),
    (3, 3540, 3810, '2026-04-30');

-- ---------------------------------------------------------------------
-- USEFUL SELECT QUERIES  (try them in MySQL Workbench)
-- ---------------------------------------------------------------------

-- Read all tables
SELECT * FROM consumers;
SELECT * FROM connections;
SELECT * FROM meter_readings;

-- Search / sort
SELECT * FROM consumers WHERE consumer_id = 1;
SELECT * FROM consumers WHERE name LIKE '%Priya%' OR phone LIKE '%98765432%';
SELECT * FROM consumers WHERE city = 'Kolkata';
SELECT * FROM consumers ORDER BY name;

-- INNER JOIN: only consumers that HAVE a connection
SELECT c.consumer_id, c.name, c.phone, cn.connection_id, cn.connection_type, cn.status
FROM consumers c
INNER JOIN connections cn ON c.consumer_id = cn.consumer_id;

-- LEFT JOIN: ALL consumers, even those without a connection
SELECT c.consumer_id, c.name, c.city, cn.connection_id, cn.connection_type
FROM consumers c
LEFT JOIN connections cn ON c.consumer_id = cn.consumer_id;

-- Consumers WITHOUT any connection
SELECT c.consumer_id, c.name
FROM consumers c
LEFT JOIN connections cn ON c.consumer_id = cn.consumer_id
WHERE cn.connection_id IS NULL;

-- JOIN all three tables
SELECT c.name, cn.connection_type, mr.previous_reading,
       mr.current_reading, mr.consumption, mr.reading_date
FROM consumers c
INNER JOIN connections cn ON c.consumer_id = cn.consumer_id
INNER JOIN meter_readings mr ON cn.connection_id = mr.connection_id
ORDER BY mr.reading_date DESC;

-- Consumer-wise water consumption
SELECT c.consumer_id, c.name, COALESCE(SUM(mr.consumption), 0) AS total_consumption
FROM consumers c
LEFT JOIN connections cn ON c.consumer_id = cn.consumer_id
LEFT JOIN meter_readings mr ON cn.connection_id = mr.connection_id
GROUP BY c.consumer_id, c.name
ORDER BY total_consumption DESC;

-- Connection-wise water consumption
SELECT cn.connection_id, c.name, cn.connection_type,
       COUNT(mr.reading_id) AS readings, COALESCE(SUM(mr.consumption), 0) AS total_consumption
FROM connections cn
INNER JOIN consumers c ON c.consumer_id = cn.consumer_id
LEFT JOIN meter_readings mr ON cn.connection_id = mr.connection_id
GROUP BY cn.connection_id, c.name, cn.connection_type;

-- Aggregate functions
SELECT COUNT(*) AS total_consumers FROM consumers;
SELECT COUNT(*) AS total_connections FROM connections;
SELECT COUNT(*) AS total_readings FROM meter_readings;
SELECT SUM(consumption) AS total_consumption FROM meter_readings;
SELECT AVG(consumption) AS average_consumption FROM meter_readings;
SELECT MAX(consumption) AS maximum_consumption FROM meter_readings;

-- Active vs inactive connections
SELECT status, COUNT(*) AS total FROM connections GROUP BY status;
