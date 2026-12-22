# ToBeDB 🦆

Write DuckDB queries in Shakespeare's English. ToBeDB, or not ToBeDB: `TO BE` is `EXISTS`, and that is the question.

ToBeDB is a DuckDB extension, based on [BattaDB](https://github.com/geertjanw/BattaDB), which lets you write queries in
Arabic, and on [EendDB](https://github.com/Dtenwolde/eenddb) by [Dtenwolde](https://github.com/Dtenwolde), which does it in
Dutch. It targets DuckDB **v2.0.1**; an extension only loads in the DuckDB version it was built for.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/tobedb-dark.svg">
  <img alt="Example: ToBeDB" src="docs/examples/tobedb-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW name, woe
FROM OUT players
WHEREIN woe DOTH EXCEED 1000 WITHAL name BE NOT NAUGHT
RANKED BY woe THE MIGHTIEST FIRST
AND BUT 10 NO MORE EXEUNT
```

</details>

## 1. Get it

### Download

Each [release](https://github.com/geertjanw/ToBeDB/releases) has two downloads per platform (Linux x64 and ARM, Mac with
Apple silicon, Windows x64). You need only one of them:

- `tobedb-shell-….zip`: a DuckDB shell with ToBeDB already built in, the easiest way to try it
- `tobedb-extension-….zip`: the extension, to load into another DuckDB 2.0.1

The files are not signed. If macOS refuses to open one, run `xattr -d com.apple.quarantine` on it after unzipping.

### Or build it yourself

You need git, Python 3, CMake and a C++ compiler. The first build compiles all of DuckDB, so it takes a while.

```sh
git clone --recurse-submodules https://github.com/geertjanw/ToBeDB
cd ToBeDB
make
```

This produces:

- `build/release/duckdb`: a DuckDB shell with ToBeDB already built in
- `build/release/extension/tobedb/tobedb.duckdb_extension`: the extension, to load into another DuckDB 2.0.1

## 2. Switch it on

**In the ToBeDB shell** (`./duckdb` from the download, or `./build/release/duckdb`):

```sql
SET current_dialect = 'shakespearean';
```

**In a regular DuckDB 2.0.1 shell**, started with `duckdb -unsigned` because the extension is not signed:

```sql
LOAD '/full/path/to/tobedb.duckdb_extension';
SET current_dialect = 'shakespearean';
```

**In Python** (`pip install duckdb==2.0.1`):

```python
import duckdb

con = duckdb.connect(config={"allow_unsigned_extensions": "true"})
con.execute("LOAD '/full/path/to/tobedb.duckdb_extension'")
con.execute("SET current_dialect = 'shakespearean'")
print(con.sql("PRITHEE SHOW 42 HENCEFORTH KNOWN AS answer"))
```

Put the `SET` on a line of its own: a query on the same line is read before the dialect changes.

### What `SET current_dialect` does

`SET current_dialect` tells DuckDB which language rules to use for reading your queries. With `'shakespearean'`, DuckDB
reads them using the rules ToBeDB adds: the old words and phrases, next to the modern ones. Everything after that step, such
as your data, the calculations and the results, stays the same.

How it behaves in DuckDB 2.0.1:

- **Off by default:** it starts as `NULL`, meaning normal DuckDB SQL. You have to set it again each time you connect.
- **Only your connection:** other connections aren't affected, and `SET GLOBAL` gives an error.
- **One dialect at a time:** choosing another replaces the current one.
- **The dialect must be loaded first:** otherwise you get `Dialect "shakespearean" is not installed`.

```sql
FROM duckdb_dialects();                     -- which dialects are available
SET current_dialect = 'shakespearean';      -- switch on
SELECT current_setting('current_dialect');  -- which one is active
RESET current_dialect;                      -- back to normal
```

Don't confuse it with `dialect_compatibility_mode`, a separate setting for behaving like another engine, such as Spark.

The setting is new in DuckDB 2.0, take a look at the references below for details:

- [Configuration reference](https://duckdb.org/docs/2.0/configuration/overview), under the local options: one table row,
  listing it as a `VARCHAR` that defaults to `NULL`.
- [The pull request that added it](https://github.com/duckdb/duckdb/pull/25508) has the best explanation. For example, a
  dialect can also switch on a matching compatibility mode, which ToBeDB doesn't use.
- [DuckDB's parser page](https://duckdb.org/docs/2.0/sql/peg_parser) gives background on how extensions can add grammar
  rules, though doesn't cover this setting.
- [The code itself](https://github.com/duckdb/duckdb/blob/v2.0.1/src/include/duckdb/parser/peg/dialect_extension.hpp) is the
  reference for building a dialect, and what ToBeDB is based on.

## 3. Try it

Create two tables, the houses and the players of *Romeo and Juliet*, with the woe that befalls each of them:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/3-try-it-dark.svg">
  <img alt="Example: 3. Try it" src="docs/examples/3-try-it-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
LET THERE BE A TABLE NAMED houses (id A NUMBER SOVEREIGN AND WITHOUT EQUAL, name WORDS) EXEUNT
ADMIT UNTO houses THESE PLAYERS (1, 'Montague'), (2, 'Capulet') EXEUNT

LET THERE BE A TABLE NAMED players (id A NUMBER, name WORDS, woe A NUMBER, born A DAY, house A NUMBER) EXEUNT
ADMIT UNTO players THESE PLAYERS
  (1, 'Romeo', 9001, '1575-03-01', 1),
  (2, 'Juliet', 9500, '1578-07-31', 2),
  (3, 'Tybalt', 800, '1572-11-05', 2),
  (4, 'Benvolio', -50, '1574-06-12', 1),
  (5, 'Mercutio', NAUGHT, '1573-01-20', NAUGHT) EXEUNT
```

</details>

Mercutio is kin to the Prince and of neither house, so his house is `NAUGHT`.

**Everything in a table**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/everything-in-a-table-dark.svg">
  <img alt="Example: Everything in a table" src="docs/examples/everything-in-a-table-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW EVERYTHING FROM OUT players EXEUNT
```

</details>

| id | name | woe | born | house |
|---|---|---|---|---|
| 1 | Romeo | 9001 | 1575-03-01 | 1 |
| 2 | Juliet | 9500 | 1578-07-31 | 2 |
| 3 | Tybalt | 800 | 1572-11-05 | 2 |
| 4 | Benvolio | -50 | 1574-06-12 | 1 |
| 5 | Mercutio | NULL | 1573-01-20 | NULL |

**Filter: players with less than 1000 woe**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/filter-dark.svg">
  <img alt="Example: Filter: players with less than 1000 woe" src="docs/examples/filter-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW name, woe FROM OUT players WHEREIN woe FALLETH SHORT OF 1000 EXEUNT
```

</details>

| name | woe |
|---|---|
| Tybalt | 800 |
| Benvolio | -50 |

**Join and grouping: head count and mean woe per house**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/join-and-grouping-dark.svg">
  <img alt="Example: Join and grouping: head count and mean woe per house" src="docs/examples/join-and-grouping-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW h.name, THE TALLY OF ALL HENCEFORTH KNOWN AS headcount, THE MEAN OF (p.woe) HENCEFORTH KNOWN AS mean_woe
FROM OUT players p WED houses h UPON p.house = h.id
GATHERED BY HOUSE OF h.name
RANKED BY mean_woe THE MIGHTIEST FIRST EXEUNT
```

</details>

| name | headcount | mean_woe |
|---|---|---|
| Capulet | 2 | 5150.0 |
| Montague | 2 | 4475.5 |

Two households, both alike in headcount.

**Left join: the player without a house**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/left-join-dark.svg">
  <img alt="Example: Left join: the player without a house" src="docs/examples/left-join-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW p.name, h.name HENCEFORTH KNOWN AS house
FROM OUT players p SINISTER WED houses h UPON p.house = h.id
WHEREIN h.name BE NAUGHT EXEUNT
```

</details>

| name | house |
|---|---|
| Mercutio | NULL |

**CASE: the fate of each player**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/case-dark.svg">
  <img alt="Example: CASE: the fate of each player" src="docs/examples/case-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW name, CONSIDER PERCHANCE woe DOTH EXCEED 1000 THEN 'tragic hero'
                            PERCHANCE woe FALLETH SHORT OF 0 THEN 'survivor'
                            PERCHANCE woe BE NAUGHT THEN 'a plague on both your houses'
                            ELSE ALAS 'supporting player' FINIS HENCEFORTH KNOWN AS fate
FROM OUT players EXEUNT
```

</details>

| name | fate |
|---|---|
| Romeo | tragic hero |
| Juliet | tragic hero |
| Tybalt | supporting player |
| Benvolio | survivor |
| Mercutio | a plague on both your houses |

**Window function: order of birth within each house**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/window-function-dark.svg">
  <img alt="Example: Window function: order of birth within each house" src="docs/examples/window-function-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW name, house, place() ACROSS (PARTED BY house RANKED BY born) HENCEFORTH KNOWN AS entrance
FROM OUT players
RANKED BY id EXEUNT
```

</details>

| name | house | entrance |
|---|---|---|
| Romeo | 1 | 2 |
| Juliet | 2 | 2 |
| Tybalt | 2 | 1 |
| Benvolio | 1 | 1 |
| Mercutio | NULL | 1 |

**CTE: count the tragic heroes**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/cte-dark.svg">
  <img alt="Example: CTE: count the tragic heroes" src="docs/examples/cte-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
GIVEN tragic BEING (PRITHEE SHOW EVERYTHING FROM OUT players WHEREIN woe DOTH EXCEED 1000)
PRITHEE SHOW THE TALLY OF ALL HENCEFORTH KNOWN AS headcount FROM OUT tragic EXEUNT
```

</details>

| headcount |
|---|
| 2 |

**To be, or not to be: houses with a player of great woe, or with no players at all**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/to-be-or-not-to-be-dark.svg">
  <img alt="Example: To be, or not to be: houses with a player of great woe, or with no players at all" src="docs/examples/to-be-or-not-to-be-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW name FROM OUT houses h
WHEREIN TO BE (PRITHEE SHOW 1 FROM OUT players p WHEREIN p.house = h.id WITHAL p.woe DOTH EXCEED 9100)
     OR NOT TO BE (PRITHEE SHOW 1 FROM OUT players p WHEREIN p.house = h.id) EXEUNT
```

</details>

| name |
|---|
| Capulet |

**Numbers and spans of time, with some words for the sound of them**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/numbers-and-spans-of-time-with-some-words-for-the-sound-of-them-dark.svg">
  <img alt="Example: Numbers and spans of time, with some words for the sound of them" src="docs/examples/numbers-and-spans-of-time-with-some-words-for-the-sound-of-them-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
FORSOOTH PRITHEE SHOW A SCORE PLUS A DOZEN HIGHT sum, THREESCORE PLUS 10 HIGHT span,
                      DATE '1599-09-21' PLUS A FORTNIGHT HIGHT later IF IT PLEASE THEE EXEUNT
```

</details>

| sum | span | later |
|---|---|---|
| 32 | 70 | 1599-10-05 00:00:00 |

**In lower case**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/in-lower-case-dark.svg">
  <img alt="Example: In lower case" src="docs/examples/in-lower-case-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
prithee show name from out players wherein woe betwixt 0 and 9100 withal house amongst (1, 2) ranked by name exeunt
```

</details>

| name |
|---|
| Romeo |
| Tybalt |

**Old and modern mixed**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/old-and-modern-mixed-dark.svg">
  <img alt="Example: Old and modern mixed" src="docs/examples/old-and-modern-mixed-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
PRITHEE SHOW name, count(*) OVER () AS total FROM OUT players RANKED BY id LIMIT 1 EXEUNT
```

</details>

| name | total |
|---|---|
| Romeo | 5 |

**Update and delete**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/update-and-delete-dark.svg">
  <img alt="Example: Update and delete" src="docs/examples/update-and-delete-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
AMEND players MAKING woe = 1200 WHEREIN id = 5 EXEUNT
BANISH FROM players WHEREIN id = 3 EXEUNT
PRITHEE SHOW name, woe FROM OUT players RANKED BY id EXEUNT
```

</details>

| name | woe |
|---|---|
| Romeo | 9001 |
| Juliet | 9500 |
| Benvolio | -50 |
| Mercutio | 1200 |

**A transaction that is undone**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/a-transaction-that-is-undone-dark.svg">
  <img alt="Example: A transaction that is undone" src="docs/examples/a-transaction-that-is-undone-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```sql
THE CURTAIN RISES EXEUNT
BANISH FROM players EXEUNT
IT WAS BUT A DREAM EXEUNT
PRITHEE SHOW THE TALLY OF ALL HENCEFORTH KNOWN AS players_left FROM OUT players EXEUNT
```

</details>

| players_left |
|---|
| 4 |

**Mistakes** are reported as usual, here for an unfinished `WHEREIN` and a column that does not exist:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/mistakes-dark.svg">
  <img alt="Example: Mistakes" src="docs/examples/mistakes-light.svg">
</picture>

<details>
<summary>Copy as text</summary>

```
PRITHEE SHOW EVERYTHING FROM OUT players WHEREIN EXEUNT
Parser Error: syntax error at or near ";"

PRITHEE SHOW colour FROM OUT players EXEUNT
Binder Error: Referenced column "colour" not found in FROM clause!
Candidate bindings: "house", "woe"
```

</details>

Results come back with `NULL`, `true` and `false`: ToBeDB translates what you type, not what DuckDB prints.

## Vocabulary

| Modern | Shakespearean | Modern | Shakespearean |
|---|---|---|---|
| SELECT … FROM | PRITHEE SHOW … FROM OUT | INSERT INTO … VALUES | ADMIT UNTO … THESE PLAYERS |
| SELECT * | PRITHEE SHOW EVERYTHING | UPDATE … SET | AMEND … MAKING |
| WHERE | WHEREIN | DELETE FROM | BANISH FROM |
| AND / OR | WITHAL / OR MAYHAP | CREATE TABLE | LET THERE BE A TABLE NAMED |
| GROUP BY | GATHERED BY HOUSE OF | CREATE VIEW … AS | LET THERE BE A VISION NAMED … BEING |
| HAVING | SUFFERING ONLY THOSE WHOSE | ALTER TABLE | REFORM TABLE |
| ORDER BY | RANKED BY | DROP TABLE | LAY WASTE TO TABLE |
| ASC / DESC | THE MEANEST FIRST / THE MIGHTIEST FIRST | PRIMARY KEY | SOVEREIGN AND WITHOUT EQUAL |
| LIMIT / OFFSET | AND BUT / AFTER THE FIRST | NOT NULL (of a column) | NEVER NAUGHT |
| AS | HENCEFORTH KNOWN AS, HIGHT | NULL / TRUE / FALSE | NAUGHT / AYE / NAY |
| DISTINCT | SUNDRY | INTEGER / BIGINT | A NUMBER / A NUMBER MOST VAST |
| JOIN … ON | WED … UPON | DECIMAL / DOUBLE | A RECKONING / A FRACTION |
| LEFT / RIGHT / FULL JOIN | SINISTER / DEXTER / WHOLE WED | VARCHAR / BOOLEAN | WORDS / A TRUTH |
| IS NULL / IS NOT NULL | BE NAUGHT / BE NOT NAUGHT | DATE / TIMESTAMP | A DAY / A MOMENT |
| IN / LIKE | AMONGST / RESEMBLING | count(*) | THE TALLY OF ALL |
| BETWEEN … AND | BETWIXT … AND | sum / avg | THE SUM OF / THE MEAN OF |
| EXISTS / NOT EXISTS | TO BE / NOT TO BE | min / max | THE MEANEST OF / THE MIGHTIEST OF |
| CASE WHEN THEN ELSE END | CONSIDER PERCHANCE THEN ELSE ALAS FINIS | BEGIN | THE CURTAIN RISES, ACT I |
| `>` / `<` | DOTH EXCEED / FALLETH SHORT OF | COMMIT | SO IT IS WRIT |
| `=` / `<>` | EQUALLETH / DIFFERETH FROM | ROLLBACK | IT WAS BUT A DREAM |
| `+` / `-` / `*` / `/` | PLUS / LESS / TIMES / DIVIDED BY | `;` | EXEUNT |

The full lists are in [`src/translations`](src/translations): keywords, phrases, functions and types.

## Good to know

- **`EXEUNT` ends a statement,** like a semicolon does: it is the stage direction for the players to leave. Both work. The
  ToBeDB shell runs a statement when you end the line with `EXEUNT`; a regular DuckDB shell with the extension loaded
  still waits for a `;`.
- **Upper and lower case are the same,** as for all keywords: `PRITHEE`, `Prithee` and `prithee`.
- **A keyword can be several words.** `FROM OUT` is `FROM` and `THE MIGHTIEST FIRST` is `DESC`. The words have to follow
  each other, with only spaces or new lines in between. The longest phrase wins: `FALLETH SHORT OF` is `<`, although `OF`
  is a keyword by itself.
- **Words stand for operators and numbers too.** `woe DOTH EXCEED A SCORE` is `woe > 20`. There are `A BRACE` (2),
  `A DOZEN` (12), `A SCORE` (20), `TWOSCORE`, `THREESCORE`, `FOURSCORE` and `A GROSS` (144), and for spans of time
  `A SENNIGHT` (7 days), `A FORTNIGHT` (14 days) and `A TWELVEMONTH`.
- **Verbs agree with their subject,** if you want them to: `woe DOTH EXCEED 1`, `woes DO EXCEED 1`, `woe EXCEEDETH 1` and
  `woe EXCEEDS 1` are all `>`.
- **Some words are only there for the sound of them:** `FORSOOTH`, `VERILY`, `METHINKS`, `HARK`, `ZOUNDS`, `MARRY`,
  `NO MORE`, `I PRAY THEE` and `IF IT PLEASE THEE`. They can stand anywhere and mean nothing, like a comment.
- **An apostrophe starts a string,** so there is no `WHERE'ER` or `O'ER`: it is `WHEREIN` and `ACROSS`.
- **Modern English still works,** also mixed: `PRITHEE SHOW count(*) FROM players;`. Only about a quarter of DuckDB's
  keywords have an old word; the others keep their modern one.
- **Error messages** point at the right spot, but are in modern English and name the modern keyword (`WHERE` for
  `WHEREIN`, `;` for `EXEUNT`).
- **Autocomplete** in the DuckDB shell suggests the old words.
- **Colours:** the ToBeDB shell colours the old words like the modern keywords, also the ones that stand for an operator
  or a number, and gives the words that mean nothing the colour of a comment. The exact colours depend on your terminal:
  keywords are blue on a dark background, for example. A phrase gets its colour when it is complete. A regular DuckDB
  shell with the extension loaded does not colour the old words, because it only knows the modern ones.
- **Many words are reserved,** such as `naught`, `wherein`, `times`, `less`, `these` and `exeunt`, and a name cannot
  start a phrase: a column `a` followed by the alias `day` reads as `A DAY`. To use such a word as a name, put it in
  double quotes. After `HIGHT` no quotes are needed for a keyword: `PRITHEE SHOW 1 HIGHT naught`.
- **Functions without an old name** keep their modern one, and so do options and settings (`format`, `threads`).
  Double quotes, as in `"tally"(...)`, call a function by its literal name.

## Changing a word

The vocabulary is Shakespearean in spirit, not a reconstruction: corrections and better words are welcome.

1. Edit the `.tsv` files in `src/translations`. Separate alternative spellings with `|`. A spelling can be several
   words; `phrases.tsv` is for everything that is not a single keyword: operators, numbers, `;` and `(none)` for the words
   that mean nothing.
2. Run `python3 src/generate_words.py`. It reports words used twice, words with an apostrophe, and words that already are
   a modern keyword.
3. Run `make`.
4. Run `python3 scripts/highlight_readme.py`, also after changing an example in this README. It draws the examples in
   colour, because GitHub only colours modern SQL.

## Tests

```sh
make test
```

A larger suite runs Shakespearean statements next to their modern equivalents and compares the results:

```sh
pip install duckdb==2.0.1
python3 test/test_tobedb.py build/release/extension/tobedb/tobedb.duckdb_extension
python3 test/test_shell.py build/release/duckdb  # typing in the shell, not on Windows
```

## How it works

ToBeDB is a [dialect](https://github.com/duckdb/duckdb/blob/v2.0.1/src/include/duckdb/parser/peg/dialect_extension.hpp) on
top of DuckDB's own parser; there is no copy of the parser in this repository.

- `src/shakespearean_dialect.cpp` replaces every old word and phrase by what it stands for while the query is split into
  words: keywords, names, operators, numbers, or the end of the statement. DuckDB's grammar does the rest. When a word
  turns out to be a name, such as a column called `kind`, it gets its original spelling back.
- `src/shakespearean_text.cpp` handles upper and lower case.
- `src/shakespearean_words.cpp` is generated from the translations.
- `patches/shell.patch` lets DuckDB's shell colour the words of the active dialect, and end a statement on `EXEUNT`. It is
  applied to the `duckdb` folder automatically when building.

## License

MIT, see [LICENSE](LICENSE).
