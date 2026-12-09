-- Jalankan dengan: docker exec -it yb-lab-node1-1 bin/ysqlsh
-- DDL + data saja; EXPLAIN dijalankan satu per satu agar bisa di-screenshot.

CREATE TABLE user_range (
    id INT,
    name VARCHAR,
    PRIMARY KEY (id ASC)
) SPLIT AT VALUES ((3), (6), (9));

INSERT INTO user_range SELECT g, 'user-' || g FROM generate_series(1, 12) g;

CREATE TABLE user_hash (
    id INT,
    name VARCHAR,
    PRIMARY KEY (id HASH)
);

INSERT INTO user_hash SELECT g, 'user-' || g FROM generate_series(1, 12) g;
