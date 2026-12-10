import hashlib
import re
import unicodedata

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

HECTARE_UNITS = {"हे", "हेक्टेयर", "हेक्टर", "हेटेयर", "हेक्टे", "ha", "hectare", "hectares"}
SQM_UNITS = {"sqm", "sqmeter", "sqmeters", "squaremeter", "squaremeters", "m2", "m²", "वर्गमीटर", "वर्गमी"}
BIGHA_UNITS = {"बीघा", "बिघा", "bigha", "beegha"}
SQM_PER_HECTARE = 10000
MJ_PER_KWH = 3.6
NASA_FILL_VALUE = -999.0

PLACE_NAMES = {
    "उत्तर प्रदेश": "Uttar Pradesh",
    "uttar pradesh": "Uttar Pradesh",
    "मटौर": "Mataur",
    "mataur": "Mataur",
    "मेरठ": "Meerut",
    "meerut": "Meerut",
    "सरधना": "Sardhana",
    "sardhana": "Sardhana",
}

HIGHWAY_ALIASES = {"NH-58": "NH-334"}
NEW_TO_OLD_HIGHWAY = {new: old for old, new in HIGHWAY_ALIASES.items()}

MINOR_MARKER = re.compile(r"\s*नाबा[0०.]*\s*आयु")
AGE_PATTERN = re.compile(r"आयु\s*([0-9०-९]+)\s*वर्ष")


def to_ascii_digits(text):
    return text.translate(DEVANAGARI_DIGITS)


def clean_text(text):
    if text is None:
        return ""
    text = unicodedata.normalize("NFC", str(text))
    return re.sub(r"\s+", " ", text).strip()


def detect_script(text):
    if re.search(r"[\u0900-\u097F]", text):
        return "Devanagari"
    if re.search(r"[A-Za-z]", text):
        return "Latin"
    return ""


def normalize_place_name(text):
    cleaned = clean_text(text)
    known = PLACE_NAMES.get(cleaned.casefold())
    if known:
        return known
    if cleaned.isascii():
        return cleaned.title()
    return cleaned


def normalize_khasra(text):
    cleaned = to_ascii_digits(clean_text(text))
    return re.sub(r"\s*/\s*", "/", cleaned)


def normalize_khata(text):
    cleaned = to_ascii_digits(clean_text(text))
    if cleaned.isdigit():
        return str(int(cleaned))
    return cleaned


def make_parcel_id(village_code, khasra_no):
    return f"P_{village_code}_{khasra_no.replace('/', '-')}"


def unit_key(unit_text):
    return re.sub(r"[\s.0०]+", "", clean_text(unit_text)).casefold()


def canonical_unit(unit_text):
    key = unit_key(unit_text)
    if key in HECTARE_UNITS:
        return "hectare"
    if key in SQM_UNITS:
        return "sqm"
    if key in BIGHA_UNITS:
        return "bigha"
    return None


def parse_number(text):
    cleaned = to_ascii_digits(clean_text(text)).replace(",", "")
    return float(cleaned)


def normalize_area(value_text, unit_text):
    value = parse_number(value_text)
    unit = canonical_unit(unit_text)
    result = {
        "original_value": clean_text(value_text),
        "original_unit": clean_text(unit_text),
        "area_ha": None,
        "area_sqm": None,
        "status": "ok",
    }
    if unit == "hectare":
        result["area_ha"] = round(value, 6)
        result["area_sqm"] = round(value * SQM_PER_HECTARE, 4)
    elif unit == "sqm":
        result["area_sqm"] = round(value, 4)
        result["area_ha"] = round(value / SQM_PER_HECTARE, 6)
    elif unit == "bigha":
        result["status"] = "bigha_not_converted"
    else:
        result["status"] = "unknown_unit"
    return result


def parse_area_text(text):
    match = re.match(r"^\s*([0-9०-९.,]+)\s*(.*)$", clean_text(text))
    if not match:
        raise ValueError(f"no number found in area text: {text!r}")
    return normalize_area(match.group(1), match.group(2))


def parse_share(text):
    cleaned = to_ascii_digits(clean_text(text))
    match = re.fullmatch(r"(\d+)\s*/\s*(\d+)", cleaned)
    if not match:
        raise ValueError(f"share is not in the form a/b: {text!r}")
    return int(match.group(1)), int(match.group(2))


def parse_owner_text(text):
    parts = [part.strip() for part in re.split(r"\s*/\s*", clean_text(text))]
    name_part = parts[0] if parts else ""
    relation = ""
    residence = ""
    if len(parts) == 2:
        relation = parts[1]
    elif len(parts) > 2:
        relation = " / ".join(parts[1:-1])
        residence = parts[-1]

    is_minor = bool(MINOR_MARKER.search(name_part))
    age_match = AGE_PATTERN.search(name_part)
    age_text = to_ascii_digits(age_match.group(1)) if age_match else ""
    if is_minor:
        name_part = clean_text(MINOR_MARKER.split(name_part)[0])

    return {
        "name": name_part,
        "relation_text": relation,
        "residence_text": residence,
        "is_minor": is_minor,
        "age_text": age_text,
        "part_count": len(parts),
    }


def comparison_key(text):
    return re.sub(r"[\s.]+", "", clean_text(text)).casefold()


def owner_identity_key(name, relation, residence):
    return "|".join(comparison_key(value) for value in (name, relation, residence))


def make_owner_id(identity_key):
    return "O_" + hashlib.sha1(identity_key.encode("utf-8")).hexdigest()[:8]


def find_duplicates(keys):
    positions = {}
    for index, key in enumerate(keys):
        positions.setdefault(key, []).append(index)
    return {key: found for key, found in positions.items() if len(found) > 1}


def nasa_value_or_none(value, fill_value=NASA_FILL_VALUE):
    if value is None:
        return None
    number = float(value)
    if number == float(fill_value):
        return None
    return number


def mj_to_kwh(megajoules):
    if megajoules is None:
        return None
    return round(megajoules / MJ_PER_KWH, 4)


def normalize_highway(text):
    refs = []
    for token in re.split(r"[/;,]", clean_text(text)):
        match = re.fullmatch(r"NH[\s-]*0*(\d+)", token.strip().upper())
        if match:
            refs.append("NH-" + match.group(1))
    if not refs:
        return clean_text(text), None
    canonical = HIGHWAY_ALIASES.get(refs[0], refs[0])
    alternate = next((ref for ref in refs if ref != canonical), None)
    if alternate is None:
        alternate = NEW_TO_OLD_HIGHWAY.get(canonical)
    return canonical, alternate
