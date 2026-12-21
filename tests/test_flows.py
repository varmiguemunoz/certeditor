import tempfile
import unittest
from pathlib import Path

import pymupdf
from textual.widgets import Input, OptionList, Static

from certeditor.certificates import Certificates
from certeditor.database import db
from certeditor.models import MODELS, FilesPaths, Users
from certeditor.repository import SQLiteRepository
from certeditor.tui.app import CertEditorApp
from certeditor.tui.screens.folder import FolderOnlyTree, FolderScreen
from certeditor.tui.screens.name import NameScreen
from certeditor.tui.screens.pdfs import PdfsScreen
from certeditor.tui.screens.settings import SettingsScreen


def create_pdf(path, *lines, fontsize=20, spacing=40):
    with pymupdf.open() as doc:
        page = doc.new_page()
        for index, line in enumerate(lines):
            page.insert_text((72, 100 + index * spacing), line, fontsize=fontsize)
        doc.save(path)


def read_pdf(path):
    with pymupdf.open(path) as doc:
        return "".join(page.get_text() for page in doc)


class Workspace(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        self.folder = root / "certs"
        self.folder.mkdir()
        self.pdf = self.folder / "cert.pdf"
        create_pdf(self.pdf, "Certifica a Juan Perez")

        original = db.database
        self.addCleanup(db.init, original, pragmas={"foreign_keys": 1})
        db.init(str(root / "test.db"), pragmas={"foreign_keys": 1})
        with db.connection_context():
            db.create_tables(MODELS)
        self.repository = SQLiteRepository()


class RepositoryTests(Workspace):
    def test_empty_database_returns_none(self):
        self.assertIsNone(self.repository.get_user())
        self.assertIsNone(self.repository.get_files_path())

    def test_saving_again_updates_the_same_row(self):
        first = self.repository.save_user("Ana")
        self.repository.save_files_path("/a", first)
        self.assertEqual(self.repository.save_user("Beto"), first)
        self.repository.save_files_path("/b", first)

        self.assertEqual(self.repository.get_user().name, "Beto")
        self.assertEqual(self.repository.get_files_path().path, "/b")
        self.assertEqual(Users.select().count(), 1)
        self.assertEqual(FilesPaths.select().count(), 1)


class CertificatesTests(Workspace):
    def generate(self, source, text, new_text):
        certificates = Certificates()
        positions = certificates.find_text_positions(source, text)
        return certificates.generate_modified_pdf(source, positions, new_text)

    def test_list_pdfs_returns_only_sorted_pdfs(self):
        create_pdf(self.folder / "a.PDF", "x")
        (self.folder / "note.txt").write_text("x")
        (self.folder / "dir.pdf").mkdir()
        names = [pdf.name for pdf in Certificates().list_pdfs(str(self.folder))]
        self.assertEqual(names, ["a.PDF", "cert.pdf"])

    def test_list_pdfs_of_missing_folder_is_empty(self):
        self.assertEqual(Certificates().list_pdfs(self.folder / "missing"), [])

    def test_generates_a_copy_in_results_and_keeps_the_original(self):
        before = self.pdf.read_bytes()
        output = self.generate(self.pdf, "Juan Perez", "Ana Muñoz")
        self.assertEqual(output, self.folder / "results" / "cert_modified.pdf")
        self.assertEqual(read_pdf(output).strip(), "Certifica a Ana Muñoz")
        self.assertEqual(self.pdf.read_bytes(), before)

    def test_generating_again_does_not_overwrite_the_previous_copy(self):
        first = self.generate(self.pdf, "Juan Perez", "Ana")
        second = self.generate(self.pdf, "Juan Perez", "Beto")
        self.assertNotEqual(first, second)
        self.assertIn("Ana", read_pdf(first))
        self.assertIn("Beto", read_pdf(second))

    def test_replaces_every_match_without_touching_close_lines(self):
        source = self.folder / "tight.pdf"
        create_pdf(source, "above", "Juan", "Juan", "below", fontsize=20, spacing=20)
        output = self.generate(source, "Juan", "Ana")
        self.assertEqual(sorted(read_pdf(output).split()), ["Ana", "Ana", "above", "below"])

    def test_long_name_stays_inside_the_page(self):
        output = self.generate(self.pdf, "Juan Perez", "Maximiliano " * 6)
        with pymupdf.open(output) as doc:
            page = doc[0]
            right = max(word[2] for word in page.get_text("words"))
            self.assertLessEqual(right, page.rect.x1)


class AppTests(Workspace):
    async def settle(self, pilot):
        # DirectoryTree keeps a loader worker alive, so waiting for all workers hangs
        await pilot.pause(0.5)

    def save_data(self):
        self.repository.save_files_path(
            str(self.folder), self.repository.save_user("Ana")
        )

    def run_app(self):
        app = CertEditorApp()
        return app, app.run_test(size=(120, 45))

    async def test_first_run_saves_name_and_folder(self):
        app, run = self.run_app()
        async with run as pilot:
            await self.settle(pilot)
            self.assertIsInstance(app.screen, NameScreen)
            await pilot.press("space", "enter")
            self.assertIsInstance(app.screen, NameScreen)
            await pilot.press(*"Ana", "enter")
            await pilot.pause(0.2)
            self.assertIsInstance(app.screen, FolderScreen)
            tree = app.screen.query_one(FolderOnlyTree)
            tree.path = self.folder
            await self.settle(pilot)
            tree.focus()
            await pilot.press("home", "enter")
            await self.settle(pilot)
            preview = app.screen.query_one("#folder-preview", Static)
            self.assertIn("cert.pdf", str(preview.render()))
            await pilot.click("#use-folder")
            await self.settle(pilot)
            self.assertIsInstance(app.screen, PdfsScreen)
        self.assertEqual(self.repository.get_user().name, "Ana")
        self.assertEqual(self.repository.get_files_path().path, str(self.folder))

    async def test_user_without_folder_starts_on_folder(self):
        self.repository.save_user("Ana")
        app, run = self.run_app()
        async with run as pilot:
            await self.settle(pilot)
            self.assertIsInstance(app.screen, FolderScreen)

    async def test_search_filters_the_tree(self):
        (self.folder / "Platzi").mkdir()
        (self.folder / "Other").mkdir()
        self.repository.save_user("Ana")
        app, run = self.run_app()
        async with run as pilot:
            tree = app.screen.query_one(FolderOnlyTree)
            tree.path = self.folder
            await self.settle(pilot)
            app.screen.query_one("#folder-search", Input).value = "plat"
            await self.settle(pilot)
            self.assertEqual([str(n.label) for n in tree.root.children], ["Platzi"])
            app.screen.query_one("#folder-search", Input).value = ""
            await self.settle(pilot)
            self.assertEqual(len(tree.root.children), 2)

    async def generate(self, pilot, text):
        pilot.app.screen.query_one("#pdf-list").focus()
        await pilot.press("home", "enter")
        pilot.app.screen.query_one("#target-text", Input).value = text
        await pilot.press("enter")
        await self.settle(pilot)
        return str(pilot.app.screen.query_one("#status-message", Static).render())

    async def test_main_flow_generates_the_certificate(self):
        self.save_data()
        app, run = self.run_app()
        async with run as pilot:
            await self.settle(pilot)
            self.assertIsInstance(app.screen, PdfsScreen)
            self.assertIn("Missing", await self.generate(pilot, "Missing"))
            self.assertFalse((self.folder / "results").exists())
            self.assertIn("cert_modified.pdf", await self.generate(pilot, "Juan Perez"))
        output = self.folder / "results" / "cert_modified.pdf"
        self.assertIn("Certifica a Ana", read_pdf(output))

    async def test_broken_pdf_reports_an_error(self):
        self.pdf.write_text("not a pdf")
        self.save_data()
        app, run = self.run_app()
        async with run as pilot:
            await self.settle(pilot)
            self.assertIn("No se pudo", await self.generate(pilot, "Juan"))

    async def test_missing_folder_shows_a_message(self):
        self.repository.save_files_path(
            str(self.folder / "missing"), self.repository.save_user("Ana")
        )
        app, run = self.run_app()
        async with run as pilot:
            await self.settle(pilot)
            self.assertEqual(app.screen.query_one(OptionList).option_count, 0)
            status = app.screen.query_one("#status-message", Static)
            self.assertIn("No hay PDFs", str(status.render()))

    async def test_settings_update_name_and_folder(self):
        self.save_data()
        other = self.folder / "other"
        other.mkdir()
        app, run = self.run_app()
        async with run as pilot:
            await self.settle(pilot)
            await pilot.press("ctrl+o")
            await self.settle(pilot)
            self.assertIsInstance(app.screen, SettingsScreen)
            name = app.screen.query_one("#settings-name", Input)
            self.assertEqual(name.value, "Ana")
            name.value = "Beto"
            await pilot.click("#choose-folder")
            await self.settle(pilot)
            app.screen.selected_path = other
            await pilot.click("#use-folder")
            await self.settle(pilot)
            self.assertIsInstance(app.screen, SettingsScreen)
            self.assertEqual(name.value, "Beto")
            await pilot.click("#save-settings")
            await self.settle(pilot)
            self.assertIsInstance(app.screen, PdfsScreen)
            self.assertIn("Beto", str(app.screen.query_one("#user-name").render()))
        self.assertEqual(self.repository.get_files_path().path, str(other))

    async def test_settings_cancel_and_invalid_folder_save_nothing(self):
        self.save_data()
        app, run = self.run_app()
        async with run as pilot:
            await self.settle(pilot)
            await pilot.press("ctrl+o")
            await self.settle(pilot)
            app.screen.query_one("#settings-name", Input).value = "Beto"
            app.screen.query_one("#settings-folder", Input).value = "/missing/folder"
            await pilot.click("#save-settings")
            self.assertIsInstance(app.screen, SettingsScreen)
            await pilot.click("#cancel-settings")
            await self.settle(pilot)
            self.assertIsInstance(app.screen, PdfsScreen)
        self.assertEqual(self.repository.get_user().name, "Ana")


if __name__ == "__main__":
    unittest.main()
