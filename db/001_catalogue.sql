-- What the shop sells.
CREATE TABLE IF NOT EXISTS products (
    id          integer PRIMARY KEY,
    name        text NOT NULL,
    kind        text NOT NULL,      -- "Hampers & Baskets"; empty if the shop didn't fill it in
    department  text NOT NULL,      -- the first part of the category: "Storage & Organization"
    category    text NOT NULL,      -- the whole path
    description text NOT NULL,
    rating      real,               -- 1 to 5 stars, empty without ratings
    ratings     integer NOT NULL    -- how many people rated it
);
CREATE INDEX IF NOT EXISTS products_by_department ON products (department, kind);

-- The index, like the one at the back of a book: one row per word, with the products that contain it.
-- products[1] belongs to points[1], and so on. The points are calculated when the index is built.
CREATE TABLE IF NOT EXISTS words (
    word     text PRIMARY KEY,
    products integer[] NOT NULL,
    points   real[] NOT NULL
);
