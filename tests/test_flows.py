import tempfile
import unittest
from pathlib import Path

import numpy as np
import pymupdf
from textual.widgets import Input, OptionList, Static

from certeditor import ocr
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


def create_image_pdf(path, text, hidden_text=False):
    """Create a page that is a picture, like a scan or an exported design."""
    with pymupdf.open() as design, pymupdf.open() as doc:
        page = design.new_page(width=600, height=300)
        page.draw_rect(page.rect, fill=(0.1, 0.1, 0.2))
        page.insert_text((60, 150), text, fontsize=30, color=(1, 0.9, 0.5))
        picture = page.get_pixmap(dpi=200)
        page = doc.new_page(width=600, height=300)
        page.insert_image(page.rect, stream=picture.tobytes("jpeg", jpg_quality=60))
        if hidden_text:
            page.insert_text((60, 150), text, fontsize=30, render_mode=3)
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
        return certificates.generate_modified_pdf(source, positions, text, new_text)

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


class OcrTests(Workspace):
    def test_ranges_ignore_case_accents_and_spacing(self):
        self.assertEqual(ocr.find_ranges("Para JUAN  PÉREZ.", "juan perez"), [(5, 11)])
        self.assertEqual(ocr.find_ranges("Ana y Ana", "ana"), [(0, 3), (6, 3)])
        self.assertEqual(ocr.find_ranges("Ana", "Beto"), [])

    @unittest.skipIf(ocr.Vision is None, "Apple Vision is only available on macOS")
    def test_replaces_text_inside_an_image(self):
        for hidden_text in (False, True):
            with self.subTest(hidden_text=hidden_text):
                source = self.folder / f"image_{hidden_text}.pdf"
                create_image_pdf(source, "Juan Perez", hidden_text)
                certificates = Certificates()
                positions = certificates.find_text_positions(source, "juan pérez")
                self.assertEqual([p["source"] for p in positions], ["image"])
                output = certificates.generate_modified_pdf(
                    source, positions, "juan perez", "Ana"
                )

                self.assertEqual(read_pdf(output).strip(), "Ana")
                self.assertEqual(certificates.find_text_positions(output, "Juan"), [])
                self.assertEqual(len(certificates.find_text_positions(output, "Ana")), 1)
                with pymupdf.open(output) as doc:
                    # The old name was wider, so its tail must be plain background
                    tail = doc[0].get_pixmap(dpi=144, clip=(130, 120, 260, 165))
                    pixels = np.frombuffer(tail.samples, np.uint8)
                    self.assertLess(int(np.ptp(pixels.reshape(-1, 3), axis=0).max()), 6)

    def test_platzi_diplomas_are_rejected(self):
        source = self.folder / "diploma.pdf"
        with pymupdf.open(self.pdf) as doc:
            doc.set_metadata({"author": "Platzi"})
            doc.save(source)
        with self.assertRaisesRegex(ValueError, "Platzi"):
            Certificates().find_text_positions(source, "Juan")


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
