"""shelf import FILE"""

from __future__ import annotations

import argparse
import csv

from shelf.store import ShelfError, Store

HEADER = ["title", "author"]


def register(subparsers) -> None:
    parser = subparsers.add_parser(
        "import", help="add books from a CSV file with a title,author header"
    )
    parser.add_argument("file", help="path to a CSV file with a title,author header")
    parser.set_defaults(handler=run)


def read_rows(path: str) -> list[tuple[str, str]]:
    """Read and check every row before anything is added to the shelf."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.reader(handle)
            header = [name.strip() for name in next(reader, [])]
            if header != HEADER:
                raise ShelfError(f'{path}: expected header "title,author"')
            rows = []
            for fields in reader:
                if not fields:
                    continue
                values = [value.strip() for value in fields]
                if len(values) != 2 or not all(values):
                    raise ShelfError(
                        f"{path} line {reader.line_num}: title and author are required"
                    )
                rows.append((values[0], values[1]))
            return rows
    except FileNotFoundError:
        raise ShelfError(f"cannot read {path}: no such file") from None
    except OSError as error:
        raise ShelfError(f"cannot read {path}: {error.strerror}") from None


def run(args: argparse.Namespace, store: Store) -> int:
    rows = read_rows(args.file)
    existing = store.load()
    known = {(book.title, book.author): book.id for book in existing}
    next_id = max((book.id for book in existing), default=0) + 1

    # Decide every row first, so repeats inside the file are caught too.
    new_rows = []
    plan = []  # ("add", index into new_rows) or ("skip", title, author, id)
    for title, author in rows:
        key = (title, author)
        if key in known:
            plan.append(("skip", title, author, known[key]))
        else:
            known[key] = next_id + len(new_rows)
            plan.append(("add", len(new_rows)))
            new_rows.append(key)

    added = store.add_many(new_rows) if new_rows else []
    skipped = 0
    for step in plan:
        if step[0] == "add":
            print(f"Added {added[step[1]]}")
        else:
            _, title, author, book_id = step
            print(f'Skipped "{title}" by {author} (already on shelf as #{book_id})')
            skipped += 1

    noun = "book" if len(added) == 1 else "books"
    summary = f"Imported {len(added)} {noun}"
    if skipped:
        dupes = "duplicate" if skipped == 1 else "duplicates"
        summary += f", skipped {skipped} {dupes}"
    print(summary + ".")
    return 0
