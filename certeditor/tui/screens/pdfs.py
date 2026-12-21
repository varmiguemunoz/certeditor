from pathlib import Path

from textual import work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, OptionList, Static


HELP = "Elige un PDF, escribe el texto a reemplazar y presiona enter."


class PdfsScreen(Screen):
    SUB_TITLE = "Elige el certificado que quieres modificar"

    BINDINGS = [
        ("ctrl+o", "app.open_settings", "Ajustes"),
    ]

    selected_pdf: Path | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="pdfs-body"):
            with Vertical(id="pdfs-sidebar"):
                with Vertical(id="user-panel", classes="panel") as panel:
                    panel.border_title = "Usuario"
                    yield Static("—", id="user-name", classes="value", markup=False)
                with Vertical(id="folder-panel", classes="panel") as panel:
                    panel.border_title = "Carpeta"
                    yield Static("—", id="folder-path", classes="value", markup=False)
            with Vertical(id="pdfs-main"):
                with Vertical(id="list-panel", classes="panel") as panel:
                    panel.border_title = "Certificados"
                    yield OptionList(id="pdf-list", markup=False)
                with Vertical(id="target-panel", classes="panel") as panel:
                    panel.border_title = "Texto a reemplazar por tu nombre"
                    yield Input(
                        placeholder="Palabra o frase tal como aparece en el PDF",
                        id="target-text",
                    )
                with Vertical(id="status-panel", classes="panel") as panel:
                    panel.border_title = "Estado"
                    yield Static(
                        HELP,
                        id="status-message",
                        classes="hint",
                        markup=False,
                    )
        yield Footer()

    def on_screen_resume(self) -> None:
        self.user = self.app.repository.get_user()
        folder = self.app.repository.get_files_path()
        self.query_one("#user-name", Static).update(self.user.name)
        self.query_one("#folder-path", Static).update(folder.path)

        self.selected_pdf = None
        self.pdfs = self.app.certificates.list_pdfs(folder.path)
        options = self.query_one("#pdf-list", OptionList)
        options.clear_options()
        options.add_options([pdf.name for pdf in self.pdfs])
        self.show_status(
            HELP
            if self.pdfs
            else "No hay PDFs en esta carpeta o ya no existe. Cámbiala en Ajustes."
        )

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.selected_pdf = self.pdfs[event.option_index]
        self.show_status(f"Seleccionado: {self.selected_pdf.name}")
        self.query_one("#target-text", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        if self.selected_pdf is None or not text:
            self.notify(
                "Elige un PDF con enter y escribe el texto a reemplazar.",
                severity="warning",
            )
            return

        self.show_status("Generando... La primera vez puede tardar un minuto.")
        self.generate(self.selected_pdf, text, self.user.name)

    @work(thread=True, exclusive=True)
    def generate(self, pdf: Path, text: str, name: str) -> None:
        certificates = self.app.certificates
        try:
            positions = certificates.find_text_positions(pdf, text)
            if positions:
                output = certificates.generate_modified_pdf(
                    pdf, positions, text, name
                )
                message = f"Generado: {output}"
            else:
                message = f"No se encontró '{text}' en {pdf.name}."
        except (OSError, RuntimeError, ValueError) as error:
            message = f"No se pudo modificar {pdf.name}: {error}"

        self.app.call_from_thread(self.show_status, message)

    def show_status(self, message: str) -> None:
        self.query_one("#status-message", Static).update(message)
