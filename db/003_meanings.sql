-- pgvector lets PostgreSQL store long rows of numbers and find the most similar ones.
CREATE EXTENSION IF NOT EXISTS vector;

-- The meaning of every product, as 384 numbers. "halfvec" stores each number in 2 bytes instead of 4.
CREATE TABLE IF NOT EXISTS meanings (
    recipe      text NOT NULL,       -- which text was given to the model (searchlight/meaning.py)
    product     integer NOT NULL,
    fingerprint text NOT NULL,       -- of the text and the model: if it changes, the numbers are made again
    meaning     halfvec(384) NOT NULL,
    PRIMARY KEY (recipe, product)
);
