# 📜 certeditor

Reemplaza texto en tus documentos PDF por tu nombre, desde la terminal.

Escribes la frase que quieres cambiar, certeditor la busca en el PDF y genera una copia nueva con tu nombre. El archivo original no se modifica.

## 📦 Instalación

```bash
brew install varmiguemunoz/tap/certeditor
```

> 🍎 Requiere una Mac con Apple Silicon y macOS 14 o superior.

## 🚀 Uso

```bash
certeditor
```

1. 👤 Escribe tu nombre.
2. 📁 Elige la carpeta donde guardas tus PDFs.
3. 📄 Selecciona un PDF con `enter`.
4. 🔎 Escribe el texto que quieres reemplazar y presiona `enter`.
5. ✅ Encuentra la copia en la carpeta `results`, junto a tus PDFs.

Tu nombre y tu carpeta quedan guardados para la próxima vez.

## ⌨️ Atajos

| Tecla | Acción |
| --- | --- |
| `enter` | Seleccionar o confirmar |
| `ctrl+o` | Abrir ajustes para cambiar tu nombre o carpeta |
| `esc` | Volver desde ajustes |
| `ctrl+q` | Salir |

## 💡 Ten en cuenta

- 🔤 El texto nuevo conserva el color y usa la fuente más parecida que tengas instalada. Si instalas la fuente original, usará esa.
- 📏 Si tu nombre es más largo que el espacio disponible, se reduce el tamaño para que quepa.
- 🖼️ Funciona con texto real y con PDFs que son una imagen, gracias al OCR de macOS. La primera vez puede tardar un minuto.
- 🎓 No modifica diplomas emitidos por Platzi: pide la corrección a Platzi.
- 🔒 Todo ocurre en tu computadora: tus PDFs no se suben a ningún lado.

## 🔄 Actualizar o desinstalar

```bash
brew update && brew upgrade certeditor
brew uninstall certeditor
```

## 🛠️ Desarrollo

Necesitas [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/varmiguemunoz/certeditor.git
cd certeditor
uv run certeditor
uv run python -m unittest
```
