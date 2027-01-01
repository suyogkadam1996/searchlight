-- The exam: real searches, and what people said about the products.
CREATE TABLE IF NOT EXISTS exam_searches (
    id   integer PRIMARY KEY,
    text text NOT NULL
);

CREATE TABLE IF NOT EXISTS exam_marks (
    search  integer NOT NULL REFERENCES exam_searches,
    product integer NOT NULL,
    mark    smallint NOT NULL CHECK (mark BETWEEN 0 AND 2),   -- 2 = right, 1 = partly right, 0 = wrong
    PRIMARY KEY (search, product)
);
