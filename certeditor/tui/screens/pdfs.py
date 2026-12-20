from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, OptionList, Static


class PdfsScreen(Screen):
    SUB_TITLE = "Elige el certificado que quieres modificar"

    BINDINGS = [
        ("ctrl+o", "app.open_settings", "Ajustes"),
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="pdfs-body"):
            with Vertical(id="pdfs-sidebar"):
                with Vertical(id="user-panel", classes="panel") as panel:
                    panel.border_title = "Usuario"
                    yield Static("—", id="user-name", classes="value")
                with Vertical(id="folder-panel", classes="panel") as panel:
                    panel.border_title = "Carpeta"
                    yield Static("—", id="folder-path", classes="value")
            with Vertical(id="pdfs-main"):
                with Vertical(id="list-panel", classes="panel") as panel:
                    panel.border_title = "Certificados"
                    yield OptionList(id="pdf-list")
                with Vertical(id="status-panel", classes="panel") as panel:
                    panel.border_title = "Estado"
                    yield Static(
                        "Selecciona un PDF y presiona enter para generar el nuevo certificado.",
                        id="status-message",
                        classes="hint",
                    )
        yield Footer()

    def on_screen_resume(self) -> None:
        # TODO: mostrar el nombre en #user-name con get_user
        # TODO: mostrar la carpeta en #folder-path con get_files_path
        # TODO: llenar #pdf-list con list_pdfs, o un aviso si no hay PDFs
        pass

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        # TODO: generar el PDF modificado con generate_modified_pdf en un worker
        # TODO: mostrar la ruta del archivo generado en #status-message
        pass
