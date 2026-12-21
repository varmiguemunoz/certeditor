from collections.abc import Iterable
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, DirectoryTree, Footer, Header, Input, Static


class FolderOnlyTree(DirectoryTree):
    search = ""

    def filter_paths(self, paths: Iterable[Path]) -> Iterable[Path]:
        root = Path(self.path)
        return [
            path
            for path in paths
            if path.is_dir()
            and not path.name.startswith(".")
            and (path.parent != root or self.search in path.name.lower())
        ]


class FolderScreen(Screen):
    SUB_TITLE = "Elige la carpeta donde guardas tus certificados"

    BINDINGS = [
        ("ctrl+o", "open_settings", "Ajustes"),
        ("escape", "cancel", "Volver"),
    ]

    selected_path: Path | None = None

    def __init__(self, pick_only: bool = False) -> None:
        super().__init__()
        self.pick_only = pick_only

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action == "cancel":
            return self.pick_only
        if action == "open_settings":
            return not self.pick_only
        return True

    def action_open_settings(self) -> None:
        self.app.action_open_settings()

    def action_cancel(self) -> None:
        self.dismiss(None)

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
                yield Static(
                    "Ninguna carpeta seleccionada", id="selected-folder", markup=False
                )
                yield Static(
                    "Aquí vas a ver los PDFs de la carpeta que elijas.",
                    id="folder-preview",
                    classes="hint",
                    markup=False,
                )
                yield Button("Usar esta carpeta", id="use-folder", variant="primary")
        yield Footer()

    def on_input_changed(self, event: Input.Changed) -> None:
        tree = self.query_one(FolderOnlyTree)
        tree.search = event.value.strip().lower()
        tree.reload()

    def on_directory_tree_directory_selected(
        self, event: DirectoryTree.DirectorySelected
    ) -> None:
        self.selected_path = event.path
        self.query_one("#selected-folder", Static).update(str(event.path))

        pdfs = self.app.certificates.list_pdfs(event.path)
        self.query_one("#folder-preview", Static).update(
            "\n".join(pdf.name for pdf in pdfs) or "No hay PDFs en esta carpeta."
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if self.selected_path is None:
            self.notify("Elige una carpeta del árbol primero.", severity="warning")
            return

        if self.pick_only:
            self.dismiss(self.selected_path)
            return

        self.app.repository.save_files_path(
            str(self.selected_path), self.app.user_id
        )
        self.app.switch_screen("pdfs")
