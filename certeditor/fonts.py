import logging
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
import pymupdf
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTCollection, TTFont, TTLibError

# Its warnings would be printed over the TUI
logging.getLogger("fontTools").setLevel(logging.ERROR)

SYSTEM = Path("/System/Library/Fonts")
FAMILIES = (
    "Arial",
    "Avenir",
    "Baskerville",
    "Charter",
    "Courier New",
    "DIN ",
    "Didot",
    "Futura",
    "Georgia",
    "GillSans",
    "Helvetica",
    "Impact",
    "Optima",
    "PTSans",
    "PTSerif",
    "Palatino",
    "Rockwell",
    "Times New Roman",
    "Trebuchet",
    "Verdana",
)
REFERENCE_SIZE = 100


class Face:
    def __init__(self, name, buffer):
        self.name = name
        self.buffer = buffer
        self.font = pymupdf.Font(fontbuffer=buffer)

    def supports(self, text):
        return all(self.font.has_glyph(ord(character)) for character in text)

    def width(self, text, size):
        return self.font.text_length(text, size)

    def ink(self, text):
        """Render text at the reference size and return its ink and offsets."""
        width = self.width(text, REFERENCE_SIZE) + 2 * REFERENCE_SIZE
        with pymupdf.open() as doc:
            page = doc.new_page(width=width, height=3 * REFERENCE_SIZE)
            origin = (REFERENCE_SIZE, 2 * REFERENCE_SIZE)
            page.insert_font("sample", fontbuffer=self.buffer)
            page.insert_text(origin, text, fontname="sample", fontsize=REFERENCE_SIZE)
            pixels = to_array(page.get_pixmap(colorspace=pymupdf.csGRAY))[:, :, 0]
        ink = 1 - pixels / 255
        bounds = ink_bounds(ink)
        if bounds is None:
            return None
        x0, y0, x1, y1 = bounds
        return ink[y0:y1, x0:x1], x0 - origin[0], y1 - origin[1]

    def subset(self, text):
        """Keep only the glyphs of text so the PDF stays small."""
        font = TTFont(BytesIO(self.buffer))
        options = Options(layout_features=[], notdef_outline=True)
        subsetter = Subsetter(options)
        subsetter.populate(text=text)
        subsetter.subset(font)
        output = BytesIO()
        font.save(output)
        return output.getvalue()


def to_array(pixmap):
    rows = np.frombuffer(pixmap.samples, dtype=np.uint8)
    return rows.reshape(pixmap.height, pixmap.stride)[
        :, : pixmap.width * pixmap.n
    ].reshape(pixmap.height, pixmap.width, pixmap.n)


def ink_bounds(ink, threshold=0.35):
    rows = np.flatnonzero((ink > threshold).any(axis=1))
    columns = np.flatnonzero((ink > threshold).any(axis=0))
    if not len(rows) or not len(columns):
        return None
    return columns[0], rows[0], columns[-1] + 1, rows[-1] + 1


def read_faces(path):
    try:
        if path.suffix.lower() == ".ttc":
            fonts = TTCollection(path).fonts
        else:
            return [Face(path.stem, path.read_bytes())]
        faces = []
        for font in fonts:
            output = BytesIO()
            font.save(output)
            name = font["name"].getDebugName(4) or path.stem
            faces.append(Face(name, output.getvalue()))
        return faces
    except (OSError, RuntimeError, TTLibError, KeyError):
        return []


@lru_cache(maxsize=1)
def available_faces():
    """Load common system fonts plus the ones the user installed."""
    paths = [
        path
        for folder in (SYSTEM, SYSTEM / "Supplemental")
        for path in sorted(folder.glob("*.tt[cf]"))
        if path.name.startswith(FAMILIES)
    ]
    for folder in (Path("/Library/Fonts"), Path.home() / "Library/Fonts"):
        paths += [
            path
            for path in sorted(folder.glob("**/*"))
            if path.suffix.lower() in (".ttf", ".otf", ".ttc")
            and "NerdFont" not in path.name
        ]
    faces = [face for path in paths for face in read_faces(path)]
    return faces or [Face("Helvetica", pymupdf.Font("helv").buffer)]


def difference(ink, face, text):
    rendered = face.ink(text)
    if rendered is None:
        return float("inf")
    sample = rendered[0]
    height, width = ink.shape
    shape = abs(np.log((width / height) / (sample.shape[1] / sample.shape[0])))
    if shape > 0.35:
        return 1 + shape
    rows = (np.arange(height) + 0.5) * sample.shape[0] / height
    columns = (np.arange(width) + 0.5) * sample.shape[1] / width
    resized = sample[rows.astype(int)][:, columns.astype(int)]
    overlap = np.minimum(ink, resized).sum() / max(np.maximum(ink, resized).sum(), 1)
    weight = abs(np.log(ink.mean() / resized.mean()))
    return (1 - overlap) + shape + weight


def closest_face(ink, text, new_text):
    """Pick the font whose drawing of text looks most like ink."""
    faces = [face for face in available_faces() if face.supports(text + new_text)]
    if not faces:
        raise ValueError("ninguna fuente disponible puede escribir tu nombre")
    return min(faces, key=lambda face: difference(ink, face, text))
