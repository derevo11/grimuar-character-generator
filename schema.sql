PRAGMA foreign_keys = ON;

CREATE TABLE races (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    speed INTEGER NOT NULL CHECK(typeof(speed) = 'integer' AND speed > 0)
);

CREATE TABLE classes (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    hit_die INTEGER NOT NULL CHECK(typeof(hit_die) = 'integer' AND hit_die > 0)
);

CREATE TABLE characters (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK(length(trim(name, ' ' || char(9,10,11,12,13,160))) > 0),
    race_id INTEGER NOT NULL REFERENCES races(id),
    class_id INTEGER NOT NULL REFERENCES classes(id),
    level INTEGER NOT NULL CHECK(typeof(level) = 'integer' AND level BETWEEN 1 AND 20),
    alignment TEXT NOT NULL,
    background TEXT NOT NULL,
    hp INTEGER NOT NULL CHECK(typeof(hp) = 'integer' AND hp > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE stats (
    character_id INTEGER PRIMARY KEY REFERENCES characters(id) ON DELETE CASCADE,
    strength INTEGER NOT NULL CHECK(typeof(strength) = 'integer' AND strength BETWEEN 3 AND 20),
    dexterity INTEGER NOT NULL CHECK(typeof(dexterity) = 'integer' AND dexterity BETWEEN 3 AND 20),
    constitution INTEGER NOT NULL CHECK(typeof(constitution) = 'integer' AND constitution BETWEEN 3 AND 20),
    intelligence INTEGER NOT NULL CHECK(typeof(intelligence) = 'integer' AND intelligence BETWEEN 3 AND 20),
    wisdom INTEGER NOT NULL CHECK(typeof(wisdom) = 'integer' AND wisdom BETWEEN 3 AND 20),
    charisma INTEGER NOT NULL CHECK(typeof(charisma) = 'integer' AND charisma BETWEEN 3 AND 20)
);

CREATE TABLE items (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE inventory (
    character_id INTEGER NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES items(id),
    PRIMARY KEY (character_id, item_id)
);

CREATE INDEX idx_characters_race ON characters(race_id);
CREATE INDEX idx_characters_class ON characters(class_id);
CREATE INDEX idx_inventory_item ON inventory(item_id);

PRAGMA user_version = 1;
