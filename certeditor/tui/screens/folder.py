from collections.abc import Iterable
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, DirectoryTree, Footer, Header, Input, Static


class FolderOnlyTree(DirectoryTree):
    def filter_paths(self, paths: Iterable[Path]) -> Iterable[Path]:
        return [path for path in paths if path.is_dir() and not path.name.startswith(".")]


class FolderScreen(Screen):
    SUB_TITLE = "Elige la carpeta donde guardas tus certificados"

    BINDINGS = [
        ("ctrl+o", "app.open_settings", "Ajustes"),
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="search-panel", classes="panel") as panel:
            panel.border_title = "Buscar"
            yield Input(placeholder="Escribe el nombre de la carpeta", id="folder-search")
        with Horizontal(id="folder-body"):
            with Vertical(id="tree-panel", classes="panel") as panel:
                panel.border_title = "Carpetas"
                yield FolderOnlyTree(Path.home(), id="folder-tree")
            with Vertical(id="selected-panel", classes="panel") as panel:
                panel.border_title = "Seleccionada"
                yield Static("Ninguna carpeta seleccionada", id="selected-folder")
                yield Static(
                    "Aquí vas a ver los PDFs de la carpeta que elijas.",
                    classes="hint",
                )
                yield Button("Usar esta carpeta", id="use-folder", variant="primary")
        yield Footer()

    def on_input_changed(self, event: Input.Changed) -> None:
        # TODO: filtrar las carpetas del árbol con event.value
        pass

    def on_directory_tree_directory_selected(
        self, event: DirectoryTree.DirectorySelected
    ) -> None:
        # TODO: mostrar event.path en #selected-folder
        pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        # TODO: guardar la carpeta con save_files_path
        # TODO: abrir la lista de PDFs con self.app.switch_screen("pdfs")
        pass
