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
    books = store.add_many(rows)
    for book in books:
        print(f"Added {book}")
    noun = "book" if len(books) == 1 else "books"
    print(f"Imported {len(books)} {noun}.")
    return 0
