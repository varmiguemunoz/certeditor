from pathlib import Path

import numpy as np
import pymupdf

from certeditor import ocr
from certeditor.fonts import REFERENCE_SIZE, closest_face, ink_bounds, to_array

HIDDEN_TEXT = 3


class Certificates:
    def list_pdfs(self, path):
        try:
            return sorted(
                file
                for file in Path(path).iterdir()
                if file.is_file() and file.suffix.lower() == ".pdf"
            )
        except OSError:
            return []

    def find_text_positions(self, path, text):
        coordinates = []
        with pymupdf.open(path) as doc:
            self.__reject_issued_diploma(doc)
            for page in doc:
                page.remove_rotation()
                visible = [
                    rect
                    for rect in page.search_for(text)
                    if self.__is_visible(page, rect)
                ]
                coordinates += [
                    {"page": page.number, "rect": rect, "source": "text"}
                    for rect in visible
                ]
                if visible and not page.get_images():
                    continue
                coordinates += [
                    {"page": page.number, "rect": rect, "source": "image"}
                    for rect in self.__find_in_image(page, text)
                    if not any(rect.intersects(other) for other in visible)
                ]

        return coordinates

    def generate_modified_pdf(self, path, positions, text, new_text):
        source = Path(path)

        with pymupdf.open(source) as doc:
            self.__reject_issued_diploma(doc)
            pages = {}
            for position in positions:
                pages.setdefault(position["page"], []).append(position)

            for number, matches in pages.items():
                self.__replace_text(doc[number], matches, text, new_text)

            output = self.__available_output(source)
            doc.save(output, garbage=3, deflate=True)

        return output

    def __reject_issued_diploma(self, doc):
        # A diploma vouches for one person, so its issuer must correct the name
        if (doc.metadata.get("author") or "").strip().lower() == "platzi":
            raise ValueError(
                "es un diploma emitido por Platzi. "
                "Corrige el nombre con Platzi y descárgalo de nuevo"
            )

    def __is_visible(self, page, rect):
        center = (rect.tl + rect.br) / 2
        operations = page.get_bboxlog()
        for span in page.get_texttrace():
            if span["type"] == HIDDEN_TEXT or not span["opacity"]:
                continue
            if center not in pymupdf.Rect(span["bbox"]):
                continue
            covered = any(
                kind == "fill-image" and center in pymupdf.Rect(bbox)
                for kind, bbox in operations[span["seqno"] + 1 :]
            )
            if not covered:
                return True
        return False

    def __zoom(self, page):
        scales = [
            image["width"] / pymupdf.Rect(image["bbox"]).width
            for image in page.get_image_info()
            if pymupdf.Rect(image["bbox"]).width > page.rect.width / 2
        ]
        return min(max(scales, default=4), 6) if scales else 4

    def __find_in_image(self, page, text):
        zoom = max(self.__zoom(page), 3)
        png = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).tobytes("png")
        width, height = page.rect.width, page.rect.height
        return [
            pymupdf.Rect(x0 * width, y0 * height, x1 * width, y1 * height)
            for x0, y0, x1, y1 in ocr.find_boxes(png, text)
        ]

    def __replace_text(self, page, matches, text, new_text):
        page.remove_rotation()
        zoom = max(self.__zoom(page), 3)
        pixels = to_array(
            page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        ).astype(float)
        plans = [
            self.__plan(page, pixels, zoom, match, text, new_text)
            for match in matches
        ]

        for match in matches:
            # Una franja angosta evita borrar las lineas vecinas
            rect = match["rect"]
            margin = rect.height * 0.3
            page.add_redact_annot(rect + (0, margin, 0, -margin), fill=False)
        page.apply_redactions(
            images=pymupdf.PDF_REDACT_IMAGE_NONE,
            graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
        )

        for index, plan in enumerate(plans):
            if plan["patch"] is not None:
                rect, patch = plan["patch"]
                page.insert_image(rect, pixmap=patch, keep_proportion=False)
            fontname = f"cert{page.number}x{index}"
            page.insert_font(fontname, fontbuffer=plan["face"].subset(new_text))
            page.insert_text(
                plan["origin"],
                new_text,
                fontname=fontname,
                fontsize=plan["size"],
                color=plan["color"],
            )

    def __plan(self, page, pixels, zoom, match, text, new_text):
        """Measure the old text to decide how the new one must look."""
        rect = match["rect"]
        pad = max(2, round(rect.height * zoom * 0.12))
        height, width = pixels.shape[:2]
        x0 = max(int(rect.x0 * zoom) - pad, 0)
        y0 = max(int(rect.y0 * zoom) - pad, 0)
        x1 = min(int(np.ceil(rect.x1 * zoom)) + pad, width)
        y1 = min(int(np.ceil(rect.y1 * zoom)) + pad, height)
        region = pixels[y0:y1, x0:x1]
        background = self.__background(region)
        distance = np.linalg.norm(region - background, axis=2)
        strongest = np.percentile(distance, 99)
        if strongest < 12:
            raise ValueError("el texto casi no se distingue del fondo")

        ink = np.clip(distance / strongest, 0, 1)
        bounds = ink_bounds(ink)
        left, top, right, bottom = bounds
        crop = ink[top:bottom, left:right]
        face = closest_face(crop, text, new_text)
        sample, offset_x, offset_y = face.ink(text)
        style = self.__text_style(page, rect) if match["source"] == "text" else None

        if style:
            size = style["size"] * np.clip(
                rect.width / face.width(text, style["size"]), 0.85, 1.15
            )
            start, baseline, color = rect.x0, style["baseline"], style["color"]
        else:
            size = REFERENCE_SIZE * (bottom - top) / sample.shape[0] / zoom
            start = (x0 + left) / zoom - offset_x * size / REFERENCE_SIZE
            baseline = (y0 + bottom) / zoom - offset_y * size / REFERENCE_SIZE
            solid = region[distance >= strongest * 0.9]
            color = tuple(float(value) / 255 for value in np.median(solid, axis=0))

        free_left, free_right = self.__free_space(
            pixels, x0 + left, y0 + top, x0 + right, y0 + bottom
        )
        old_width = (right - left) / zoom
        middle = start + old_width / 2
        centered = abs(middle - page.rect.width / 2) < page.rect.width * 0.01
        if centered:
            space = old_width + 2 * min(free_left, free_right) / zoom
        else:
            space = old_width + free_right / zoom
        new_width = face.width(new_text, size)
        if new_width > space:
            size *= space / new_width
            new_width = space
        if centered:
            start = middle - new_width / 2

        patch = None
        if not style:
            border = np.concatenate(
                [distance[0], distance[-1], distance[:, 0], distance[:, -1]]
            )
            if np.percentile(border, 95) < 12:
                clean = background
            else:
                # Con un fondo irregular solo se repinta el texto viejo y su borde
                mask = self.__grow(distance > 10, max(1, round(zoom / 3)))
                clean = np.where(mask[:, :, None], background, region)
            clean = np.clip(clean, 0, 255).astype(np.uint8)
            patch = (
                pymupdf.Rect(x0, y0, x1, y1) / zoom,
                pymupdf.Pixmap(
                    pymupdf.csRGB, x1 - x0, y1 - y0, clean.tobytes(), False
                ),
            )

        return {
            "face": face,
            "size": float(size),
            "origin": (float(start), float(baseline)),
            "color": color,
            "patch": patch,
        }

    def __background(self, region):
        """Estimate the background by blending the colors around the text."""

        def smooth(edge):
            typical = np.median(edge, axis=0)
            strange = np.linalg.norm(edge - typical, axis=1) > 20
            return np.where(strange[:, None], typical, edge)

        height, width = region.shape[:2]
        top, bottom = smooth(region[0]), smooth(region[-1])
        left, right = smooth(region[:, 0]), smooth(region[:, -1])
        down = np.linspace(0, 1, height)[:, None, None]
        across = np.linspace(0, 1, width)[None, :, None]
        vertical = top[None] * (1 - down) + bottom[None] * down
        horizontal = left[:, None] * (1 - across) + right[:, None] * across
        return (vertical + horizontal) / 2

    def __grow(self, mask, steps):
        for _ in range(steps):
            padded = np.pad(mask, 1)
            mask = np.logical_or.reduce(
                [
                    padded[1 + row : padded.shape[0] - 1 + row,
                           1 + column : padded.shape[1] - 1 + column]
                    for row in (-1, 0, 1)
                    for column in (-1, 0, 1)
                ]
            )
        return mask

    def __free_space(self, pixels, x0, y0, x1, y1):
        """Count the empty pixels at both sides before any other content."""
        gap = round((y1 - y0) * 0.4)

        def empty(columns):
            if not columns.shape[1]:
                return 0
            reference = np.median(columns[:, : max(gap // 2, 1)], axis=(0, 1))
            busy = (np.linalg.norm(columns - reference, axis=2) > 30).any(axis=0)
            busy[: max(gap // 2, 1)] = False
            limit = np.argmax(busy) if busy.any() else len(busy)
            return max(int(limit) - gap, 0)

        return empty(pixels[y0:y1, :x0][:, ::-1]), empty(pixels[y0:y1, x1:])

    def __text_style(self, page, rect):
        middle = (rect.y0 + rect.y1) / 2
        for block in page.get_text("dict", clip=rect)["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    if span["bbox"][1] <= middle <= span["bbox"][3]:
                        return {
                            "size": span["size"],
                            "baseline": span["origin"][1],
                            "color": pymupdf.sRGB_to_pdf(span["color"]),
                        }
        return None

    def __available_output(self, source):
        results = source.parent / "results"
        results.mkdir(exist_ok=True)
        output = results / f"{source.stem}_modified.pdf"
        number = 2
        while output.exists():
            output = results / f"{source.stem}_modified_{number}.pdf"
            number += 1
        return output

    def validate_pdf(self, path, position, expected_text):
        with pymupdf.open(path) as document:
            page = document[position["page"]]
            extracted_text = page.get_textbox(position["rect"])

        return extracted_text.strip() == expected_text.strip()
