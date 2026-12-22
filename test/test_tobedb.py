"""Runs every Shakespearean query next to its modern equivalent and compares column names and rows.

pip install duckdb==2.0.1
python test/test_tobedb.py path/to/tobedb.duckdb_extension
"""

import os
import sys
import tempfile

import duckdb

PAIRS = [
    (
        'LET THERE BE A TABLE NAMED players (id A NUMBER SOVEREIGN AND WITHOUT EQUAL, name WORDS NEVER NAUGHT, woe A FRACTION, born A DAY, house A NUMBER)',
        'CREATE TABLE players (id INTEGER PRIMARY KEY, name VARCHAR NOT NULL, woe DOUBLE, born DATE, house INTEGER)',
    ),
    (
        "ADMIT UNTO players THESE PLAYERS (1, 'Romeo', 1.2, '1595-01-05', 1), (2, 'Juliet', 1.5, '1595-03-01', 1), (3, 'Mercutio', NAUGHT, '1596-07-09', 2), (4, 'Tybalt', 0.9, '1596-08-01', 9)",
        "INSERT INTO players VALUES (1,'Romeo',1.2,'1595-01-05',1),(2,'Juliet',1.5,'1595-03-01',1),(3,'Mercutio',NULL,'1596-07-09',2),(4,'Tybalt',0.9,'1596-08-01',9)",
    ),
    (
        "CONJURE TABLE houses BEING PRITHEE SHOW EVERYTHING FROM OUT (NAMELY (1, 'Montague'), (2, 'Capulet'), (3, 'Escalus')) h(id, name)",
        "CREATE TABLE houses AS SELECT * FROM (VALUES (1,'Montague'),(2,'Capulet'),(3,'Escalus')) h(id, name)",
    ),
    (
        "PRITHEE SHOW EVERYTHING FROM OUT players WHEREIN woe DOTH EXCEED 1 WITHAL name RESEMBLING '%u%'",
        "SELECT * FROM players WHERE woe > 1 AND name LIKE '%u%'",
    ),
    (
        "PRITHEE SHOW EVERYTHING FROM OUT players WHEREIN name NOT RESEMBLING '%u%'",
        "SELECT * FROM players WHERE name NOT LIKE '%u%'",
    ),
    (
        "PRITHEE SHOW EVERYTHING FROM OUT players WHEREIN name LOOSELY RESEMBLING 'r%'",
        "SELECT * FROM players WHERE name ILIKE 'r%'",
    ),
    (
        'PRITHEE SHOW name FROM OUT players WHEREIN woe BE NAUGHT OR MAYHAP id AMONGST (1, 2) RANKED BY id',
        'SELECT name FROM players WHERE woe IS NULL OR id IN (1,2) ORDER BY id',
    ),
    (
        'PRITHEE SHOW name FROM OUT players WHEREIN woe BE NOT NAUGHT RANKED BY woe THE MIGHTIEST FIRST NAUGHTS HINDMOST AND BUT 2 AFTER THE FIRST 1',
        'SELECT name FROM players WHERE woe IS NOT NULL ORDER BY woe DESC NULLS LAST LIMIT 2 OFFSET 1',
    ),
    (
        'PRITHEE SHOW name FROM OUT players WHEREIN id NOT BETWIXT 2 AND 3 RANKED BY EVERY ONE',
        'SELECT name FROM players WHERE id NOT BETWEEN 2 AND 3 ORDER BY ALL',
    ),
    (
        'PRITHEE SHOW name FROM OUT players WHEREIN id NOT AMONG (1, 2) RANKED BY id THE MEANEST FIRST',
        'SELECT name FROM players WHERE id NOT IN (1,2) ORDER BY id ASC',
    ),
    (
        'PRITHEE SHOW id FROM OUT players WHEREIN woe EXCEEDETH 1 WITHAL woe FALLETH SHORT OF 1.4 OR MAYHAP id EQUALLETH 4 OR MAYHAP id DIFFERETH FROM id RANKED BY id',
        'SELECT id FROM players WHERE woe > 1 AND woe < 1.4 OR id = 4 OR id <> id ORDER BY id',
    ),
    (
        'PRITHEE SHOW id FROM OUT players WHEREIN id IS NO LESS THAN 2 WITHAL id IS NO MORE THAN 3 RANKED BY id',
        'SELECT id FROM players WHERE id >= 2 AND id <= 3 ORDER BY id',
    ),
    (
        'PRITHEE SHOW id PLUS 1 HIGHT a1, id LESS 1 HIGHT b1, id TIMES 2 HIGHT c1, id DIVIDED BY 2 HIGHT d1 FROM OUT players RANKED BY id',
        'SELECT id + 1 AS a1, id - 1 AS b1, id * 2 AS c1, id / 2 AS d1 FROM players ORDER BY id',
    ),
    (
        "PRITHEE SHOW name JOINED WITH ' of Verona' HIGHT title FROM OUT players RANKED BY id",
        "SELECT name || ' of Verona' AS title FROM players ORDER BY id",
    ),
    (
        'PRITHEE SHOW house, THE TALLY OF ALL HENCEFORTH KNOWN AS headcount, THE MEAN OF (woe) HENCEFORTH KNOWN AS mean_woe FROM OUT players GATHERED BY HOUSE OF house SUFFERING ONLY THOSE WHOSE THE TALLY OF ALL DOTH EXCEED 1',
        'SELECT house, count(*) AS headcount, avg(woe) AS mean_woe FROM players GROUP BY house HAVING count(*) > 1',
    ),
    (
        'PRITHEE SHOW house, tally(*) FROM OUT players GATHERED BY house RANKED BY house',
        'SELECT house, count(*) FROM players GROUP BY house ORDER BY house',
    ),
    ('PRITHEE SHOW SUNDRY house FROM OUT players RANKED BY house', 'SELECT DISTINCT house FROM players ORDER BY house'),
    ('PRITHEE SHOW THE TALLY OF (SUNDRY house) FROM OUT players', 'SELECT count(DISTINCT house) FROM players'),
    (
        'PRITHEE SHOW THE SUM OF (id), THE MEANEST OF (woe), THE MIGHTIEST OF (woe), mightiest(id), meanest(id) FROM OUT players',
        'SELECT sum(id), min(woe), max(woe), max(id), min(id) FROM players',
    ),
    (
        'PRITHEE SHOW p.name, h.name HIGHT home FROM OUT players p WED houses h UPON p.house = h.id RANKED BY p.id',
        'SELECT p.name, h.name AS home FROM players p JOIN houses h ON p.house = h.id ORDER BY p.id',
    ),
    (
        'PRITHEE SHOW p.name, h.name FROM OUT players p SINISTER WED houses h UPON p.house = h.id RANKED BY p.id',
        'SELECT p.name, h.name FROM players p LEFT JOIN houses h ON p.house = h.id ORDER BY p.id',
    ),
    (
        'PRITHEE SHOW p.name, h.name FROM OUT players p DEXTER WED houses h UPON p.house = h.id RANKED BY EVERY ONE',
        'SELECT p.name, h.name FROM players p RIGHT JOIN houses h ON p.house = h.id ORDER BY ALL',
    ),
    (
        'PRITHEE SHOW p.name, h.name FROM OUT players p WHOLE OUTWARD WED houses h UPON p.house = h.id RANKED BY EVERY ONE',
        'SELECT p.name, h.name FROM players p FULL OUTER JOIN houses h ON p.house = h.id ORDER BY ALL',
    ),
    (
        'PRITHEE SHOW p.name FROM OUT players p INWARD WED houses h UPON p.house = h.id RANKED BY p.name',
        'SELECT p.name FROM players p INNER JOIN houses h ON p.house = h.id ORDER BY p.name',
    ),
    (
        'PRITHEE SHOW THE TALLY OF ALL FROM OUT players ATHWART WED houses',
        'SELECT count(*) FROM players CROSS JOIN houses',
    ),
    (
        'PRITHEE SHOW EVERYTHING FROM OUT players BY NATURE SINISTER WED houses RANKED BY id',
        'SELECT * FROM players NATURAL LEFT JOIN houses ORDER BY id',
    ),
    (
        'PRITHEE SHOW EVERYTHING FROM OUT players WED houses BY MEANS OF (id) RANKED BY id',
        'SELECT * FROM players JOIN houses USING (id) ORDER BY id',
    ),
    (
        'PRITHEE SHOW name FROM OUT players p SEMI WED houses h UPON p.house = h.id RANKED BY name',
        'SELECT name FROM players p SEMI JOIN houses h ON p.house = h.id ORDER BY name',
    ),
    (
        "PRITHEE SHOW name, CONSIDER PERCHANCE woe DOTH EXCEED 1 THEN 'tragic' PERCHANCE woe BE NAUGHT THEN 'unknown' ELSE ALAS 'merry' FINIS HENCEFORTH KNOWN AS fate FROM OUT players RANKED BY id",
        "SELECT name, CASE WHEN woe > 1 THEN 'tragic' WHEN woe IS NULL THEN 'unknown' ELSE 'merry' END AS fate FROM players ORDER BY id",
    ),
    (
        "PRITHEE SHOW CONSIDER SHOULD id EXCEED 2 THEN 'late' OTHERWISE 'early' FINIS HIGHT entrance FROM OUT players RANKED BY id",
        "SELECT CASE WHEN id > 2 THEN 'late' ELSE 'early' END AS entrance FROM players ORDER BY id",
    ),
    (
        'PRITHEE SHOW id, THE SUM OF (id) ACROSS (RANKED BY id ROWS BETWIXT 1 FOREGOING AND THIS PRESENT ROW) HIGHT s1 FROM OUT players RANKED BY id',
        'SELECT id, sum(id) OVER (ORDER BY id ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS s1 FROM players ORDER BY id',
    ),
    (
        'PRITHEE SHOW id, THE SUM OF (id) ACROSS (RANKED BY id ROWS BETWIXT THIS PRESENT ROW AND BOUNDLESS ENSUING) HIGHT s1 FROM OUT players RANKED BY id',
        'SELECT id, sum(id) OVER (ORDER BY id ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING) AS s1 FROM players ORDER BY id',
    ),
    (
        'PRITHEE SHOW name, place() ACROSS (PARTED BY house RANKED BY woe THE MIGHTIEST FIRST) HIGHT r FROM OUT players RANKED BY EVERY ONE',
        'SELECT name, row_number() OVER (PARTITION BY house ORDER BY woe DESC) AS r FROM players ORDER BY ALL',
    ),
    (
        'PRITHEE SHOW name FROM OUT players ADMITTING ONLY THOSE WHOSE place() ACROSS (PARTED BY house RANKED BY id) = 1 RANKED BY id',
        'SELECT name FROM players QUALIFY row_number() OVER (PARTITION BY house ORDER BY id) = 1 ORDER BY id',
    ),
    (
        'PRITHEE SHOW station() ACROSS w HIGHT r FROM OUT players CASEMENT w BEING (RANKED BY id) RANKED BY r',
        'SELECT rank() OVER w AS r FROM players WINDOW w AS (ORDER BY id) ORDER BY r',
    ),
    (
        'PRITHEE SHOW id, erstwhile(id) ACROSS (RANKED BY id) HIGHT p, hereafter(id) ACROSS (RANKED BY id) HIGHT n FROM OUT players RANKED BY id',
        'SELECT id, lag(id) OVER (ORDER BY id) AS p, lead(id) OVER (ORDER BY id) AS n FROM players ORDER BY id',
    ),
    (
        'GIVEN tragic BEING (PRITHEE SHOW EVERYTHING FROM OUT players WHEREIN woe DOTH EXCEED 1) PRITHEE SHOW THE TALLY OF ALL FROM OUT tragic',
        'WITH tragic AS (SELECT * FROM players WHERE woe > 1) SELECT count(*) FROM tragic',
    ),
    (
        'GIVEN EVER RETURNING r(x) BEING (PRITHEE SHOW 1 TOGETHER WITH EVERY ONE PRITHEE SHOW x PLUS 1 FROM OUT r WHEREIN x FALLETH SHORT OF 5) PRITHEE SHOW THE SUM OF (x) FROM OUT r',
        'WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM r WHERE x < 5) SELECT sum(x) FROM r',
    ),
    ('PRITHEE SHOW 1 HIGHT x TOGETHER WITH PRITHEE SHOW 1', 'SELECT 1 AS x UNION SELECT 1'),
    (
        'PRITHEE SHOW id FROM OUT players IN COMMON WITH PRITHEE SHOW id FROM OUT houses RANKED BY id',
        'SELECT id FROM players INTERSECT SELECT id FROM houses ORDER BY id',
    ),
    (
        'PRITHEE SHOW id FROM OUT players SAVE PRITHEE SHOW id FROM OUT houses',
        'SELECT id FROM players EXCEPT SELECT id FROM houses',
    ),
    (
        "PRITHEE SHOW TRANSMUTE('12' INTO A NUMBER) PLUS 1, TRANSMUTE(4 = 4 HIGHT PROSE), '7'::A NUMBER MOST VAST",
        "SELECT CAST('12' AS INTEGER) + 1, CAST(4 = 4 AS TEXT), '7'::BIGINT",
    ),
    ("PRITHEE SHOW ESSAY TO TRANSMUTE('duck' INTO A NUMBER) HIGHT n", "SELECT TRY_CAST('duck' AS INTEGER) AS n"),
    (
        "PRITHEE SHOW DATE '1599-01-31' PLUS A SPAN OF 1 MONTH HIGHT d, A FORTNIGHT HIGHT f, A SENNIGHT HIGHT s, A TWELVEMONTH HIGHT t",
        "SELECT DATE '1599-01-31' + INTERVAL 1 MONTH AS d, INTERVAL 14 DAYS AS f, INTERVAL 7 DAYS AS s, INTERVAL 12 MONTHS AS t",
    ),
    (
        'PRITHEE SHOW A BRACE HIGHT b, A DOZEN HIGHT d, A SCORE HIGHT s, THREESCORE PLUS 10 HIGHT span, FOURSCORE HIGHT f, A GROSS HIGHT g',
        'SELECT 2 AS b, 12 AS d, 20 AS s, 60 + 10 AS span, 80 AS f, 144 AS g',
    ),
    (
        'PRITHEE SHOW PLUCK(YEAR FROM OUT born) HIGHT y, PLUCK(MONTH FROM OUT born) HIGHT m FROM OUT players RANKED BY id',
        'SELECT EXTRACT(YEAR FROM born) AS y, EXTRACT(MONTH FROM born) AS m FROM players ORDER BY id',
    ),
    (
        'PRITHEE SHOW WHICHEVER BE NOT NAUGHT (woe, 0) HIGHT w1 FROM OUT players RANKED BY id',
        'SELECT COALESCE(woe, 0) AS w1 FROM players ORDER BY id',
    ),
    (
        'PRITHEE SHOW EVERYTHING WITHHOLDING (born, woe) FROM OUT players RANKED BY id',
        'SELECT * EXCLUDE (born, woe) FROM players ORDER BY id',
    ),
    (
        'PRITHEE SHOW EVERYTHING SUPPLANT (id TIMES 10 HIGHT id) FROM OUT houses',
        'SELECT * REPLACE (id * 10 AS id) FROM houses',
    ),
    (
        'PRITHEE SHOW name FROM OUT houses h WHEREIN THERE BE (PRITHEE SHOW 1 FROM OUT players WHEREIN players.house = h.id) RANKED BY name',
        'SELECT name FROM houses h WHERE EXISTS (SELECT 1 FROM players WHERE players.house = h.id) ORDER BY name',
    ),
    (
        'PRITHEE SHOW name FROM OUT houses h WHEREIN THERE BE NO (PRITHEE SHOW 1 FROM OUT players WHEREIN players.house = h.id)',
        'SELECT name FROM houses h WHERE NOT EXISTS (SELECT 1 FROM players WHERE players.house = h.id)',
    ),
    # the question
    (
        'PRITHEE SHOW name FROM OUT houses h WHEREIN TO BE (PRITHEE SHOW 1 FROM OUT players WHEREIN players.house = h.id) RANKED BY name',
        'SELECT name FROM houses h WHERE EXISTS (SELECT 1 FROM players WHERE players.house = h.id) ORDER BY name',
    ),
    (
        'PRITHEE SHOW name FROM OUT houses h WHEREIN NOT TO BE (PRITHEE SHOW 1 FROM OUT players WHEREIN players.house = h.id)',
        'SELECT name FROM houses h WHERE NOT EXISTS (SELECT 1 FROM players WHERE players.house = h.id)',
    ),
    (
        'PRITHEE SHOW TO BE (PRITHEE SHOW 1) OR NOT TO BE (PRITHEE SHOW 1) HIGHT the_question',
        'SELECT EXISTS (SELECT 1) OR NOT EXISTS (SELECT 1) AS the_question',
    ),
    (
        'PRITHEE SHOW proclaim(name), whisper(name), measure(name) FROM OUT houses RANKED BY id',
        'SELECT upper(name), lower(name), length(name) FROM houses ORDER BY id',
    ),
    (
        'PRITHEE SHOW AYE HIGHT t, NAY HIGHT f, NAUGHT HIGHT n, SOOTH HIGHT s',
        'SELECT TRUE AS t, FALSE AS f, NULL AS n, TRUE AS s',
    ),
    ('PRITHEE SHOW THE SUM OF (x) FROM OUT range(10) r(x)', 'SELECT sum(x) FROM range(10) r(x)'),
    (
        'PRITHEE SHOW tally(*) SIFTED (WHEREIN woe DOTH EXCEED 1) FROM OUT players',
        'SELECT count(*) FILTER (WHERE woe > 1) FROM players',
    ),
    ('AMEND players MAKING woe = 2.25 WHEREIN id = 3', 'UPDATE players SET woe = 2.25 WHERE id = 3'),
    (
        "ADMIT OR SUPPLANT UNTO players THESE (4, 'Paris', 1, '1596-08-01', 2)",
        "INSERT OR REPLACE INTO players VALUES (4,'Paris',1,'1596-08-01',2)",
    ),
    (
        "ADMIT OR HEED NOT UNTO players THESE (4, 'x', 1, '1596-08-01', 2)",
        "INSERT OR IGNORE INTO players VALUES (4,'x',1,'1596-08-01',2)",
    ),
    (
        "ADMIT UNTO players THESE (4, 'x', 1, '1596-08-01', 2) UPON QUARREL SUFFER IT",
        "INSERT INTO players VALUES (4,'x',1,'1596-08-01',2) ON CONFLICT DO NOTHING",
    ),
    ('BANISH FROM players WHEREIN id = 1 YIELDING name', 'DELETE FROM players WHERE id = 1 RETURNING name'),
    ('PRITHEE SHOW EVERYTHING FROM OUT players RANKED BY id', 'SELECT * FROM players ORDER BY id'),
    (
        "REFORM TABLE players BESTOW COLUMN colour PROSE FAILING WHICH 'white'",
        "ALTER TABLE players ADD COLUMN colour TEXT DEFAULT 'white'",
    ),
    ('REFORM TABLE players RECHRISTEN COLUMN colour TO hue', 'ALTER TABLE players RENAME COLUMN colour TO hue'),
    ('PRITHEE SHOW EVERYTHING FROM OUT players RANKED BY id', 'SELECT * FROM players ORDER BY id'),
    (
        'LET THERE BE A VISION NAMED merry BEING PRITHEE SHOW name FROM OUT players WHEREIN woe FALLETH SHORT OF 2',
        'CREATE VIEW merry AS SELECT name FROM players WHERE woe < 2',
    ),
    ('PRITHEE SHOW EVERYTHING FROM OUT merry RANKED BY name', 'SELECT * FROM merry ORDER BY name'),
    (
        'CONJURE OR SUPPLANT VISION merry BEING PRITHEE SHOW id FROM OUT players WHEREIN woe FALLETH SHORT OF 2',
        'CREATE OR REPLACE VIEW merry AS SELECT id FROM players WHERE woe < 2',
    ),
    ('PRITHEE SHOW EVERYTHING FROM OUT merry RANKED BY id', 'SELECT * FROM merry ORDER BY id'),
    ('CONJURE TABLE SHOULD NONE EXIST players (x PROSE)', 'CREATE TABLE IF NOT EXISTS players (x TEXT)'),
    ('CONJURE TABLE IF NOT TO BE players (x PROSE)', 'CREATE TABLE IF NOT EXISTS players (x TEXT)'),
    ('REFORM TABLE players RECHRISTEN COLUMN hue TO "be"', 'ALTER TABLE players RENAME COLUMN hue TO "be"'),
    ('REFORM TABLE players RECHRISTEN COLUMN "be" TO hue', 'ALTER TABLE players RENAME COLUMN "be" TO hue'),
    ('CONJURE FLEETING TABLE shades (x A NUMBER)', 'CREATE TEMP TABLE shades (x INTEGER)'),
    ('CONJURE SUCCESSION s1 START WITH 5 INCREMENT BY 2', 'CREATE SEQUENCE s1 START WITH 5 INCREMENT BY 2'),
    ("PRITHEE SHOW nextval('s1'), nextval('s1')", "SELECT nextval('s1'), nextval('s1')"),
    ('CONJURE INCANTATION twice(x) BEING x TIMES 2', 'CREATE MACRO twice(x) AS x * 2'),
    ('PRITHEE SHOW twice(21)', 'SELECT twice(21)'),
    ("CONJURE KIND stature BEING ONE OF ('low', 'high')", "CREATE TYPE stature AS ENUM ('low', 'high')"),
    ("PRITHEE SHOW 'high'::stature", "SELECT 'high'::stature"),
    ('CONJURE TABLE parent (id A NUMBER SOVEREIGN KEY)', 'CREATE TABLE parent (id INTEGER PRIMARY KEY)'),
    (
        'CONJURE TABLE child (id A NUMBER, parent A NUMBER, OUTLANDISH KEY (parent) BEHOLDEN TO parent (id), ENSURE (id DOTH EXCEED 0), PEERLESS (id))',
        'CREATE TABLE child (id INTEGER, parent INTEGER, FOREIGN KEY (parent) REFERENCES parent (id), CHECK (id > 0), UNIQUE (id))',
    ),
    (
        'CONJURE TABLE kinds (a1 A SMALL NUMBER, b1 A VAST NUMBER, c1 A TRUTH, d1 A MOMENT, e1 WORDS, f1 A RECKONING(5,2), g1 A FRACTION, h1 A TIME OF DAY, i1 PROSE, j1 A DAY)',
        'CREATE TABLE kinds (a1 SMALLINT, b1 BIGINT, c1 BOOLEAN, d1 TIMESTAMP, e1 VARCHAR, f1 DECIMAL(5,2), g1 DOUBLE, h1 TIME, i1 TEXT, j1 DATE)',
    ),
    ('LIMN kinds', 'DESCRIBE kinds'),
    ('LIMN child', 'DESCRIBE child'),
    ('REVEAL TABLES', 'SHOW TABLES'),
    ('THE CURTAIN RISES', 'BEGIN'),
    ('BANISH FROM players', 'DELETE FROM players'),
    ('IT WAS BUT A DREAM', 'ROLLBACK'),
    ('PRITHEE SHOW THE TALLY OF ALL FROM OUT players', 'SELECT count(*) FROM players'),
    ('ACT I', 'BEGIN'),
    ("AMEND players MAKING name = 'Rosaline' WHEREIN id = 2", "UPDATE players SET name = 'Rosaline' WHERE id = 2"),
    ('SO IT IS WRIT', 'COMMIT'),
    ('PRITHEE SHOW name FROM OUT players WHEREIN id = 2', 'SELECT name FROM players WHERE id = 2'),
    ('CONJURE REALM verona', 'CREATE SCHEMA verona'),
    ('CONJURE TABLE verona.geese (x A NUMBER)', 'CREATE TABLE verona.geese (x INTEGER)'),
    ('RAZE REALM verona AND ALL THEREIN', 'DROP SCHEMA verona CASCADE'),
    (
        "TRANSCRIBE (PRITHEE SHOW EVERYTHING FROM OUT houses) TO 'houses.csv' (format csv, header AYE)",
        "COPY (SELECT * FROM houses) TO 'houses.csv' (format csv, header TRUE)",
    ),
    ("PRITHEE SHOW EVERYTHING FROM OUT peruse_csv('houses.csv')", "SELECT * FROM read_csv('houses.csv')"),
    ('CONJURE TABLE h2 (id A NUMBER, name WORDS)', 'CREATE TABLE h2 (id INTEGER, name VARCHAR)'),
    ("TRANSCRIBE h2 FROM OUT 'houses.csv'", "COPY h2 FROM 'houses.csv'"),
    ('PRITHEE SHOW EVERYTHING FROM OUT h2', 'SELECT * FROM h2'),
    ('LAY WASTE TO TABLE child', 'DROP TABLE child'),
    ('RAZE TABLE SHOULD IT EXIST child', 'DROP TABLE IF EXISTS child'),
    ('PURGE h2', 'TRUNCATE h2'),
    # several statements, ended by EXEUNT or by a semicolon
    ('PRITHEE SHOW 1 EXEUNT PRITHEE SHOW 2 HIGHT two EXEUNT', 'SELECT 1; SELECT 2 AS two;'),
    ('PRITHEE SHOW 1; PRITHEE SHOW 3 HIGHT three EXEUNT', 'SELECT 1; SELECT 3 AS three;'),
    # words that are only there for the sound of them
    ('FORSOOTH PRITHEE SHOW 42 HIGHT answer IF IT PLEASE THEE EXEUNT', 'SELECT 42 AS answer;'),
    (
        'HARK PRITHEE SHOW name FROM OUT houses RANKED BY id AND BUT 1 NO MORE',
        'SELECT name FROM houses ORDER BY id LIMIT 1',
    ),
    # words inside quotes and comments are left alone
    (
        'PRITHEE SHOW \'exeunt; naught\', "name", $$forsooth$$ /* exeunt; */ FROM OUT houses -- exeunt',
        'SELECT \'exeunt; naught\', "name", $$forsooth$$ FROM houses',
    ),
    # upper and lower case, and the modern words
    ('prithee show name from out houses ranked by name and but 1', 'SELECT name FROM houses ORDER BY name LIMIT 1'),
    (
        'Prithee Show name FROM houses ORDER BY name The Mightiest First LIMIT 1',
        'SELECT name FROM houses ORDER BY name DESC LIMIT 1',
    ),
    # a keyword used as a name keeps its spelling
    (
        'PRITHEE SHOW 1 HIGHT kind, 2 HIGHT Span, 3 HIGHT TRUTH, 4 HIGHT present',
        'SELECT 1 AS kind, 2 AS Span, 3 AS TRUTH, 4 AS present',
    ),
    (
        'CONJURE TABLE names (kind A NUMBER, vision PROSE, realm PROSE, strife PROSE)',
        'CREATE TABLE names (kind INTEGER, vision TEXT, realm TEXT, strife TEXT)',
    ),
    ('LIMN names', 'DESCRIBE names'),
    # reserved words can be names when they are quoted
    (
        'PRITHEE SHOW 1 HIGHT "naught", 2 HIGHT "exeunt", 3 HIGHT "wherein"',
        'SELECT 1 AS "naught", 2 AS "exeunt", 3 AS "wherein"',
    ),
    ('DECREE threads = 1', 'SET threads = 1'),
    ('RESTORE threads', 'RESET threads'),
    ('UNFOLD PRITHEE SHOW 1', 'EXPLAIN SELECT 1'),
    ('ABRIDGE houses', 'SUMMARIZE houses'),
    ('REPAIR TO memory', 'USE memory'),
]


def run(con, query):
    result = con.execute(query)
    return [d[0] for d in result.description or []], result.fetchall()


shakespearean = duckdb.connect(config={"allow_unsigned_extensions": "true"})
modern = duckdb.connect()
shakespearean.execute(f"LOAD '{os.path.abspath(sys.argv[1])}'")
shakespearean.execute("SET current_dialect = 'shakespearean'")
os.chdir(tempfile.mkdtemp())  # some statements write a file
failures = 0
for then, now in PAIRS:
    expected = run(modern, now)
    try:
        actual = run(shakespearean, then)
    except duckdb.Error as e:
        actual = e
    if repr(actual) != repr(expected):
        failures += 1
        print(f"FAIL {then}\n  expected {expected}\n  actual   {actual}")
print(f"{len(PAIRS) - failures} of {len(PAIRS)} passed")
sys.exit(failures > 0)
