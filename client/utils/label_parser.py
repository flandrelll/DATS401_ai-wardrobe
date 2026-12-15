import re
import unicodedata


MATERIALS = [
    "cotton", "polyester", "silk", "wool",
    "cashmere", "linen", "nylon", "viscose",
    "rayon", "elastane", "spandex", "acrylic",
    "lyocell", "modal", "polyamide", "acetate",
    "alpaca", "mohair",
    "羊绒", "羊毛", "棉", "锦纶", "涤纶",
    "聚酯纤维", "氨纶", "桑蚕丝", "真丝",
    "亚麻", "粘胶纤维", "莱赛尔纤维", "腈纶"
]


SIZE_LINE = (
    r"(?:EU|US|UK|AU|FR|IT)\s*\d{1,2}(?:\.5)?"
    r"|\d{1,2}(?:\.5)?"
    r"|XXS|XS|S|M|L|XL|XXL|XXXL|[2-5]XL"
    r"|\d{3}/\d{2,3}[A-Z]?"
)


def normalize_text(text):

    text = unicodedata.normalize("NFKC", text or "")

    return "\n".join(
        line.strip()
        for line in text.splitlines()
        if line.strip()
    )


def extract_brand(text):

    match = re.search(
        r"(?:\bbrand\b|品牌)[ \t]*[:：][ \t]*([^\n]+)",
        text,
        re.I
    )

    return match.group(1).strip() if match else ""


def is_size_line(line):

    return bool(
        re.fullmatch(SIZE_LINE, line.strip(), re.I)
    )


def extract_size(text, allow_bare_number=False):

    for line in text.splitlines():

        match = re.match(
            r"(?:\bsize\b|尺码|号型)[ \t]*[:：]?[ \t]*(.+)$",
            line,
            re.I
        )

        if match and is_size_line(match.group(1)):
            return match.group(1).strip().upper()

        if is_size_line(line):

            bare_number = re.fullmatch(
                r"\d{1,2}(?:\.5)?",
                line
            )

            if allow_bare_number or not bare_number:
                return line.upper()

    return ""


def extract_material(text):

    material_pattern = "|".join(
        re.escape(item)
        for item in sorted(
            MATERIALS, key=len, reverse=True
        )
    )

    percentage = r"(\d{1,3}(?:\.\d+)?)"

    pattern = (
        rf"{percentage}[ \t]*%[ \t]*({material_pattern})"
        rf"|({material_pattern})[ \t]*{percentage}[ \t]*%"
    )

    results = []

    for match in re.finditer(pattern, text, re.I):

        if match.group(1):
            value = match.group(1)
            material = match.group(2)
        else:
            value = match.group(4)
            material = match.group(3)

        if not 0 < float(value) <= 100:
            continue

        item = f"{value}% {material.title()}"

        if item not in results:
            results.append(item)

    return ", ".join(results)


def extract_country(text):

    match = re.search(
        r"(?:\bmade in\b|产地|原产国)[ \t]*[:：]?[ \t]*([^\n]+)",
        text,
        re.I
    )

    return match.group(1).strip() if match else ""


def extract_care(text):

    english = (
        r"\b(?:wash\w*|bleach\w*|dry\w*|"
        r"iron\w*|clean\w*|softener\w*|tumble\w*)\b"
    )

    chinese = (
        "洗", "漂白", "晾干", "干燥",
        "熨", "柔软剂", "拉链", "烘干"
    )

    return "\n".join(
        line for line in text.splitlines()
        if re.search(english, line, re.I)
        or any(word in line for word in chinese)
    )


def parse_labels(brand_text="", care_text=""):

    brand_text = normalize_text(brand_text)
    care_text = normalize_text(care_text)

    combined = "\n".join((brand_text, care_text))

    brand = extract_brand(combined)

    size = (
        extract_size(brand_text, allow_bare_number=True)
        or extract_size(care_text)
    )

    if not brand:

        candidates = []

        for line in brand_text.splitlines():

            if (
                is_size_line(line)
                or extract_size(line, True)
                or extract_material(line)
                or extract_country(line)
                or extract_care(line)
                or not any(c.isalpha() for c in line)
            ):
                continue

            if line not in candidates:
                candidates.append(line)

        if len(candidates) == 1:
            brand = candidates[0]

    return {
        "brand": brand,
        "size": size,
        "material": extract_material(combined),
        "country_of_origin": extract_country(combined),
        "care_instructions": care_text,
        "brand_label_text": brand_text,
        "care_label_text": care_text,
        "requires_review": True
    }
