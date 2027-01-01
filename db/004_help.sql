-- Help for the customer: filters, typing mistakes, suggestions while typing.

-- Filters. One row for each property: (123, 'color', 'Gray'), (123, 'material', 'Metal')
CREATE TABLE IF NOT EXISTS product_facets (
    product integer NOT NULL,
    facet   text NOT NULL,
    value   text NOT NULL,
    PRIMARY KEY (product, facet, value)
);
CREATE INDEX IF NOT EXISTS facets_by_value ON product_facets (facet, value);

-- Every word as it is written in the catalogue, and how many products use it.
CREATE TABLE IF NOT EXISTS spellings (
    word     text PRIMARY KEY,
    products integer NOT NULL
);

CREATE TABLE IF NOT EXISTS suggestions (
    text     text PRIMARY KEY,
    products integer NOT NULL
);
