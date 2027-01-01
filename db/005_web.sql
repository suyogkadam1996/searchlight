-- Only for the web app: who can sign in, and what customers typed.
CREATE TABLE IF NOT EXISTS users (
    email         text PRIMARY KEY,
    name          text NOT NULL,
    role          text NOT NULL,
    password_hash text NOT NULL
);

-- No names and no addresses. "visit" is a random number, and everything is deleted after a day.
CREATE TABLE IF NOT EXISTS search_log (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    visit     text NOT NULL,
    at        timestamptz NOT NULL DEFAULT now(),
    typed     text NOT NULL,
    corrected text,                       -- searched for this instead
    unknown   text[] NOT NULL,            -- words that no product has
    found     integer NOT NULL,           -- products on the two lists together
    picked    integer                     -- the place of the product the customer wanted; empty = none
);
CREATE INDEX IF NOT EXISTS search_log_by_visit ON search_log (visit, id);
