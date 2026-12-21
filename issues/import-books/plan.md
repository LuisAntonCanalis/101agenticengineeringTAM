# Plan: `shelf import FILE`

Add a command, `python3 -m shelf import FILE`, that reads a CSV file with a `title,author` header and adds the books that are new to the shelf.

Branch: `s2-import-csv`

## Status

- [x] Task 1: import new books from a CSV (commit `13d359d`)
- [x] Task 2: skip a row whose exact title and author are already on the shelf (commit `1c47054`)

## Decision: duplicates

**Chosen: option A, skip and report.** A row whose exact title and author are already on the shelf is not added. It is reported, and the import continues and exits 0.

Options considered:

| Option | What happens | Why you'd choose it |
|---|---|---|
| **A. Skip and report** (chosen) | The duplicate isn't added; a `Skipped …` line is printed and the import continues. | Safe to rerun the same file, and nothing is lost silently. |
| B. Skip silently | The duplicate isn't added and nothing is printed, apart from a count at most. | The quietest output, but a mistaken skip goes unnoticed. |
| C. Fail the whole import | Exit 1 on the first duplicate and write nothing. | Strict, but the sample `books.csv` would fail and every rerun would be an error. |
| D. Add it anyway | The duplicate gets a new id, like `shelf add` today. | Allows re-reads, but goes against "new books only" and a rerun doubles the shelf. |

Other defaults: matching is exact and case-sensitive, after trimming spaces around each value. Imported books get the status `to-read`.

## Context

- Commands are discovered automatically from `shelf/commands/`, so `cli.py` doesn't change. The module is `import_books.py` because `import` is a Python keyword.
- `Store.add()` loads and saves the whole file on every call, so the import uses a new bulk method that saves once.
- The sample `books.csv` has 7 rows but only 5 distinct books (*A Wizard of Earthsea* and *Piranesi* appear twice), and `"I, Robot"` has a comma inside quotes.
- Problems the user can fix raise `ShelfError` (exit 1, `shelf: error: …`); usage errors exit 2 through argparse.

## Task 1: Import new books from a CSV — done (`13d359d`)

**Goal:** `python3 -m shelf import FILE` reads a CSV with a `title,author` header and adds each row as a `to-read` book.

- [x] New `shelf/commands/import_books.py` registers `import FILE`.
- [x] New `Store.add_many(rows)` in `shelf/store.py`: ids continue after the highest existing id, and the shelf is saved once.
- [x] The file is read with the standard-library `csv` module, so quoted commas work. The invisible marker Excel adds at the start of some files is ignored, and spaces around values are trimmed.
- [x] The whole file is checked before anything is written. Each of these exits 1 and leaves the shelf unchanged:
  - missing file: `cannot read FILE: no such file`
  - wrong header: `FILE: expected header "title,author"`
  - empty title or author: `FILE line N: title and author are required`
- [x] Output: one `Added #id [to-read] Title by Author` line per book, then `Imported N books.` (`1 book.` for one)
- [x] Tests: `ImportCommandTest` in `tests/test_cli.py` (7 tests) and `test_add_many_continues_ids_and_saves_once` in `tests/test_store.py`
- [x] `python3 -m unittest`: 27 tests, OK

## Task 2: Skip a row whose exact title and author are already on the shelf — done (commit `1c47054`)

**Goal:** a row that matches a book already on the shelf, by exact title and author after trimming, is skipped and reported, and the rest of the import continues.

- [x] Build a lookup from `(title, author)` to book id from the existing shelf, and add each newly imported row to it, so repeats inside the CSV are caught too.
- [x] For a skipped row, print `Skipped "Title" by Author (already on shelf as #id)` in file order, between the `Added` lines.
- [x] Summary: `Imported N books, skipped M duplicates.` (`Imported N books.` when nothing is skipped). Exit code 0.
- [x] Tests:
  - [x] A book already on the shelf is skipped, and the message names its id.
  - [x] A row repeated inside the CSV is added once and skipped the second time.
  - [x] Running the same import twice adds nothing the second time.
  - [x] Matching is exact: `piranesi`, or the same title with a different author, is still added.
  - [x] Importing a copy of the sample `books.csv` into an empty shelf gives:
    ```
    Added #1 [to-read] A Wizard of Earthsea by Ursula K. Le Guin
    Added #2 [to-read] Piranesi by Susanna Clarke
    Skipped "A Wizard of Earthsea" by Ursula K. Le Guin (already on shelf as #1)
    Added #3 [to-read] I, Robot by Isaac Asimov
    Added #4 [to-read] A Psalm for the Wild-Built by Becky Chambers
    Skipped "Piranesi" by Susanna Clarke (already on shelf as #2)
    Added #5 [to-read] The Fifth Season by N. K. Jemisin
    Imported 5 books, skipped 2 duplicates.
    ```
- [x] `python3 -m unittest`: 33 tests, OK (includes a regression test that a skip names the id the book was really given)
