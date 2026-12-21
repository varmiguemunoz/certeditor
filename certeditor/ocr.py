import unicodedata

try:
    import Vision
    from Foundation import NSData
except ImportError:  # Apple Vision only exists on macOS
    Vision = None


def simplify(text):
    """Return comparable characters and the original index of each one."""
    characters, indexes = [], []
    for index, character in enumerate(text):
        if character.isspace():
            continue
        base = unicodedata.normalize("NFD", character)[0].casefold()
        characters.extend(base)
        indexes.extend([index] * len(base))
    return "".join(characters), indexes


def find_ranges(line, text):
    """Find text in line ignoring case, accents and spacing."""
    haystack, indexes = simplify(line)
    needle, _ = simplify(text)
    ranges = []
    start = haystack.find(needle) if needle else -1
    while start != -1:
        first, last = indexes[start], indexes[start + len(needle) - 1]
        ranges.append((first, last - first + 1))
        start = haystack.find(needle, start + len(needle))
    return ranges


def find_boxes(png, text):
    """Return the normalized (x0, y0, x1, y1) boxes where text is visible."""
    if Vision is None:
        return []

    data = NSData.dataWithBytes_length_(png, len(png))
    handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(data, None)
    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setUsesLanguageCorrection_(False)
    success, error = handler.performRequests_error_([request], None)
    if not success:
        raise RuntimeError(f"el OCR de macOS no está disponible ({error})")

    boxes = []
    for observation in request.results() or []:
        candidate = observation.topCandidates_(1)[0]
        for text_range in find_ranges(candidate.string(), text):
            found, _ = candidate.boundingBoxForRange_error_(text_range, None)
            if found is None:
                continue
            box = found.boundingBox()
            x, y = box.origin.x, box.origin.y
            width, height = box.size.width, box.size.height
            boxes.append((x, 1 - y - height, x + width, 1 - y))
    return boxes
