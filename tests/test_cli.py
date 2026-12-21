from tests.support import PROJECT_ROOT, ShelfTestCase


class AddCommandTest(ShelfTestCase):
    def test_add_prints_the_new_book(self):
        result = self.shelf("add", "Dune", "Frank Herbert")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Added #1 [to-read] Dune by Frank Herbert\n")

    def test_add_writes_to_shelf_path_and_not_to_home(self):
        self.shelf("add", "Dune", "Frank Herbert")

        self.assertTrue(self.shelf_path.exists())
        self.assertFalse((self.home / ".shelf.json").exists())


class ListCommandTest(ShelfTestCase):
    def test_an_empty_shelf_explains_how_to_add_a_book(self):
        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Your shelf is empty", result.stdout)

    def test_list_shows_every_book_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")

        result = self.shelf("list")

        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [reading] Kindred by Octavia E. Butler",
        ])


class ListByStatusTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")
        self.shelf("add", "Beloved", "Toni Morrison", "--status", "done")
        self.shelf("add", "Piranesi", "Susanna Clarke", "--status", "reading")

    def test_status_shows_only_matching_books_in_id_order(self):
        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "#2 [reading] Kindred by Octavia E. Butler",
            "#4 [reading] Piranesi by Susanna Clarke",
        ])

    def test_each_valid_status_is_accepted(self):
        expected = {
            "to-read": ["#1 [to-read] Dune by Frank Herbert"],
            "reading": [
                "#2 [reading] Kindred by Octavia E. Butler",
                "#4 [reading] Piranesi by Susanna Clarke",
            ],
            "done": ["#3 [done] Beloved by Toni Morrison"],
        }
        for status, lines in expected.items():
            with self.subTest(status=status):
                result = self.shelf("list", "--status", status)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), lines)

    def test_list_without_status_still_shows_every_book(self):
        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 4)

    def test_an_invalid_status_is_a_usage_error_listing_valid_values(self):
        result = self.shelf("list", "--status", "finished")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        for status in ("to-read", "reading", "done"):
            self.assertIn(status, result.stderr)


class ListByStatusWithNoMatchTest(ShelfTestCase):
    def test_no_matching_books_names_the_requested_status(self):
        self.shelf("add", "Dune", "Frank Herbert")

        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status reading.\n")

    def test_an_empty_shelf_with_a_status_reports_no_matches(self):
        result = self.shelf("list", "--status", "done")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status done.\n")


class StartAndFinishCommandTest(ShelfTestCase):
    def test_start_then_finish_a_book(self):
        self.shelf("add", "Dune", "Frank Herbert")

        started = self.shelf("start", "1")
        finished = self.shelf("finish", "1")

        self.assertEqual(started.stdout, "Started #1 [reading] Dune by Frank Herbert\n")
        self.assertEqual(finished.stdout, "Finished #1 [done] Dune by Frank Herbert\n")

    def test_an_unknown_id_is_an_error(self):
        result = self.shelf("finish", "42")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "shelf: error: no book with id 42\n")


class UsageTest(ShelfTestCase):
    def test_a_missing_command_is_a_usage_error(self):
        result = self.shelf()

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf", result.stderr)


class ImportCommandTest(ShelfTestCase):
    def write_csv(self, text: str, name: str = "books.csv"):
        path = self.home / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_import_adds_every_row_in_file_order(self):
        path = self.write_csv(
            "title,author\n"
            "Dune,Frank Herbert\n"
            '"I, Robot",Isaac Asimov\n'
        )

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Dune by Frank Herbert",
            "Added #2 [to-read] I, Robot by Isaac Asimov",
            "Imported 2 books.",
        ])
        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [to-read] I, Robot by Isaac Asimov",
        ])

    def test_ids_continue_after_existing_books(self):
        self.shelf("add", "Kindred", "Octavia E. Butler")
        path = self.write_csv("title,author\nDune,Frank Herbert\n")

        result = self.shelf("import", str(path))

        self.assertEqual(result.stdout.splitlines(), [
            "Added #2 [to-read] Dune by Frank Herbert",
            "Imported 1 book.",
        ])

    def test_values_are_trimmed_and_a_byte_order_mark_is_ignored(self):
        path = self.write_csv("﻿title, author\n  Dune ,  Frank Herbert \n")

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[0], "Added #1 [to-read] Dune by Frank Herbert")

    def test_a_missing_file_is_an_error(self):
        missing = self.home / "missing.csv"

        result = self.shelf("import", str(missing))

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, f"shelf: error: cannot read {missing}: no such file\n")
        self.assertFalse(self.shelf_path.exists())

    def test_a_wrong_header_is_an_error_and_changes_nothing(self):
        self.shelf("add", "Kindred", "Octavia E. Butler")
        before = self.shelf_path.read_text(encoding="utf-8")
        path = self.write_csv("name,writer\nDune,Frank Herbert\n")

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, f'shelf: error: {path}: expected header "title,author"\n')
        self.assertEqual(self.shelf_path.read_text(encoding="utf-8"), before)

    def test_an_incomplete_row_is_an_error_and_nothing_is_imported(self):
        path = self.write_csv("title,author\nDune,Frank Herbert\nKindred,\n")

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            result.stderr, f"shelf: error: {path} line 3: title and author are required\n"
        )
        self.assertFalse(self.shelf_path.exists())

    def test_import_without_a_file_is_a_usage_error(self):
        result = self.shelf("import")

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf import", result.stderr)

    def test_a_book_already_on_the_shelf_is_skipped(self):
        self.shelf("add", "Dune", "Frank Herbert")
        path = self.write_csv("title,author\nDune,Frank Herbert\nKindred,Octavia E. Butler\n")

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            'Skipped "Dune" by Frank Herbert (already on shelf as #1)',
            "Added #2 [to-read] Kindred by Octavia E. Butler",
            "Imported 1 book, skipped 1 duplicate.",
        ])

    def test_a_row_repeated_in_the_file_is_added_once(self):
        path = self.write_csv("title,author\nDune,Frank Herbert\nDune,Frank Herbert\n")

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Dune by Frank Herbert",
            'Skipped "Dune" by Frank Herbert (already on shelf as #1)',
            "Imported 1 book, skipped 1 duplicate.",
        ])

    def test_running_the_same_import_twice_adds_nothing_the_second_time(self):
        path = self.write_csv("title,author\nDune,Frank Herbert\nKindred,Octavia E. Butler\n")
        self.shelf("import", str(path))
        before = self.shelf_path.read_text(encoding="utf-8")

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            'Skipped "Dune" by Frank Herbert (already on shelf as #1)',
            'Skipped "Kindred" by Octavia E. Butler (already on shelf as #2)',
            "Imported 0 books, skipped 2 duplicates.",
        ])
        self.assertEqual(self.shelf_path.read_text(encoding="utf-8"), before)

    def test_a_skip_names_the_id_the_repeated_book_was_actually_given(self):
        # Regression: run() predicts the ids add_many will assign. On a shelf
        # that already has books, the prediction must match the real id.
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler")
        path = self.write_csv("title,author\nPiranesi,Susanna Clarke\n  Piranesi , Susanna Clarke\n")

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #3 [to-read] Piranesi by Susanna Clarke",
            'Skipped "Piranesi" by Susanna Clarke (already on shelf as #3)',
            "Imported 1 book, skipped 1 duplicate.",
        ])
        self.assertIn("#3 [to-read] Piranesi by Susanna Clarke", self.shelf("list").stdout)

    def test_matching_is_exact(self):
        self.shelf("add", "Piranesi", "Susanna Clarke")
        path = self.write_csv(
            "title,author\npiranesi,Susanna Clarke\nPiranesi,Someone Else\n"
        )

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #2 [to-read] piranesi by Susanna Clarke",
            "Added #3 [to-read] Piranesi by Someone Else",
            "Imported 2 books.",
        ])

    def test_importing_the_sample_file(self):
        sample = (PROJECT_ROOT / "books.csv").read_text(encoding="utf-8")
        path = self.write_csv(sample)

        result = self.shelf("import", str(path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] A Wizard of Earthsea by Ursula K. Le Guin",
            "Added #2 [to-read] Piranesi by Susanna Clarke",
            'Skipped "A Wizard of Earthsea" by Ursula K. Le Guin (already on shelf as #1)',
            "Added #3 [to-read] I, Robot by Isaac Asimov",
            "Added #4 [to-read] A Psalm for the Wild-Built by Becky Chambers",
            'Skipped "Piranesi" by Susanna Clarke (already on shelf as #2)',
            "Added #5 [to-read] The Fifth Season by N. K. Jemisin",
            "Imported 5 books, skipped 2 duplicates.",
        ])
