from pathlib import Path

import pymupdf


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
            for page in doc:
                for rect in page.search_for(text):
                    coordinates.append({"page": page.number, "rect": rect})

        return coordinates

    def generate_modified_pdf(self, path, positions, text):
        source = Path(path)

        with pymupdf.open(source) as doc:
            pages = {}
            for position in positions:
                pages.setdefault(position["page"], []).append(position["rect"])

            for number, rects in pages.items():
                self.__replace_text(doc[number], rects, text)

            output = self.__available_output(source)
            doc.save(output)

        return output

    def __replace_text(self, page, rects, text):
        styles = [self.__text_style(page, rect) for rect in rects]

        for rect in rects:
            # Una franja angosta evita borrar las lineas vecinas
            margin = rect.height * 0.3
            page.add_redact_annot(rect + (0, margin, 0, -margin), fill=False)
        page.apply_redactions(
            images=pymupdf.PDF_REDACT_IMAGE_NONE,
            graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
        )

        for rect, style in zip(rects, styles):
            size = style["size"]
            width = pymupdf.get_text_length(text, style["font"], size)
            available = page.rect.x1 - rect.x0
            if width > available:
                size *= available / width
            page.insert_text(
                (rect.x0, style["baseline"]),
                text,
                fontname=style["font"],
                fontsize=size,
                color=style["color"],
            )

    def __text_style(self, page, rect):
        for block in page.get_text("dict", clip=rect)["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    middle = (rect.y0 + rect.y1) / 2
                    if span["bbox"][1] <= middle <= span["bbox"][3]:
                        bold = span["flags"] & pymupdf.TEXT_FONT_BOLD
                        return {
                            "size": span["size"],
                            "baseline": span["origin"][1],
                            "color": pymupdf.sRGB_to_pdf(span["color"]),
                            "font": "hebo" if bold else "helv",
                        }

        return {
            "size": rect.height * 0.72,
            "baseline": rect.y1 - rect.height * 0.2,
            "color": (0, 0, 0),
            "font": "helv",
        }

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
