import re
import html
import unicodedata
from pathlib import Path
from datetime import datetime

import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = BASE_DIR / "data" / "raw" / "electronics_product.csv"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

FINAL_FILE = OUTPUT_DIR / "electronics_catalogue_final.csv"
EXCLUDED_FILE = OUTPUT_DIR / "electronics_excluded.csv"
REVIEW_FILE = OUTPUT_DIR / "electronics_manual_review.csv"
REPORT_FILE = OUTPUT_DIR / "electronics_quality_report.txt"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MIN_SMARTPHONE_PRICE = 100
MIN_AUDIO_PRICE = 20


# ============================================================
# BRAND DATABASE
# ============================================================

BRANDS = {
    "Apple": ["apple"],
    "Samsung": ["samsung"],
    "Redmi": ["redmi"],
    "Xiaomi": ["xiaomi"],
    "POCO": ["poco"],
    "OnePlus": ["oneplus", "one plus"],
    "Realme": ["realme"],
    "OPPO": ["oppo"],
    "Vivo": ["vivo"],
    "iQOO": ["iqoo"],
    "Motorola": ["motorola", "moto"],
    "Nokia": ["nokia"],
    "Google": ["google"],
    "Nothing": ["nothing"],
    "Infinix": ["infinix"],
    "Tecno": ["tecno"],
    "Lava": ["lava"],
    "boAt": ["boat"],
    "Fire-Boltt": ["fire-boltt", "fire boltt"],
    "Boult Audio": ["boult audio"],
    "Boult": ["boult"],
    "Noise": ["noise"],
    "JBL": ["jbl"],
    "Sony": ["sony"],
    "Zebronics": ["zebronics"],
    "pTron": ["ptron"],
    "Mivi": ["mivi"],
    "truke": ["truke"],
    "Wings": ["wings"],
    "Blaupunkt": ["blaupunkt"],
    "Cosmic Byte": ["cosmic byte"],
    "Skullcandy": ["skullcandy"],
    "Sennheiser": ["sennheiser"],
    "Philips": ["philips"],
    "Jabra": ["jabra"],
    "Anker": ["anker"],
    "Bose": ["bose"],
    "Marshall": ["marshall"],
    "Audio-Technica": ["audio-technica", "audio technica"],
    "CrossBeats": ["crossbeats"],
    "Redgear": ["redgear"],
    "Logitech": ["logitech"],
    "HP": ["hp"],
    "Kratos": ["kratos"],
    "Ambrane": ["ambrane"],
    "Oraimo": ["oraimo"],
    "Portronics": ["portronics"],
    "Kanget": ["kanget"],
    "Costar": ["costar"],
    "WeCool": ["wecool"],
    "Clavier": ["clavier"],
    "Aroma": ["aroma"],
    "Syncwire": ["syncwire"],
    "Spigen": ["spigen"],
    "UBON": ["ubon"],
    "GOVO": ["govo"],
    "Infinity": ["infinity"],
    "Celly": ["celly"],
    "EDYELL": ["edyell"],
    "INSTAPLAY": ["instaplay"],
    "Careflection": ["careflection"],
    "D2Q": ["d2q"],
    "Amazon Basics": ["amazon basics"],
    "Wayona": ["wayona"],
    "Sounce": ["sounce"],
    "Tukzer": ["tukzer"],
    "Ringke": ["ringke"],
    "Gizga Essentials": ["gizga essentials"],
}


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(value):

    if pd.isna(value):
        return ""

    text = html.unescape(str(value))
    text = unicodedata.normalize("NFKC", text)

    replacements = {
        "â‚¹": "₹",
        "Â": "",
        "â€™": "'",
        "â€œ": '"',
        "â€": '"',
        "–": "-",
        "—": "-",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = text.lower()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def matches_any(text, patterns):
    return any(re.search(pattern, text) for pattern in patterns)


# ============================================================
# BRAND EXTRACTION
# ============================================================

def extract_brand(title):

    normalized = normalize_text(title)

    aliases = []

    for brand, brand_aliases in BRANDS.items():
        for alias in brand_aliases:
            aliases.append((brand, alias))

    aliases.sort(
        key=lambda item: len(item[1]),
        reverse=True,
    )

    for brand, alias in aliases:

        pattern = (
            r"^"
            + re.escape(alias)
            + r"(?=\s|[-:/,()]|$)"
        )

        if re.search(pattern, normalized):
            return brand

    return ""


# ============================================================
# SMARTPHONE SPECIFICATION EXTRACTION
# ============================================================

def extract_smartphone_ram(title):
    """
    Extract physical RAM from a smartphone product title.
    Ignore virtual RAM marketing claims.
    """

    text = normalize_text(title)

    configuration_patterns = [
        r"\b(\d{1,2})\s*gb\s*ram\s*[,/]\s*\d{2,4}\s*gb\s*(?:internal\s*)?storage\b",
        r"\b(\d{1,2})\s*gb\s*[,/]\s*\d{2,4}\s*gb\s*(?:internal\s*)?storage\b",
        r"\b(\d{1,2})\s*gb\s*ram\s*\+\s*\d{2,4}\s*gb\s*(?:storage|rom)\b",
    ]

    for pattern in configuration_patterns:

        match = re.search(pattern, text)

        if match:
            value = int(match.group(1))

            if 1 <= value <= 32:
                return f"{value} GB"

    physical_text = re.split(
        r"\b(?:upto|up to)\s*\d{1,2}\s*gb\s*ram\b",
        text,
        maxsplit=1,
    )[0]

    match = re.search(
        r"\b(\d{1,2})\s*gb\s*ram\b",
        physical_text,
    )

    if match:
        value = int(match.group(1))

        if 1 <= value <= 32:
            return f"{value} GB"

    return ""


def extract_smartphone_storage(title):
    """
    Extract internal storage from a smartphone product title.
    Avoid extracting battery capacity, RAM, or external memory.
    """

    text = normalize_text(title)

    patterns = [
        r"\b\d{1,2}\s*gb\s*ram\s*[,/]\s*(\d{2,4})\s*gb\s*(?:internal\s*)?storage\b",
        r"\b\d{1,2}\s*gb\s*ram\s*[,/]\s*(\d{2,4})\s*storage\b",
        r"\b\d{1,2}\s*gb\s*ram\s*[,/]\s*(\d{2,4})\s*gb\b",
        r"\b\d{1,2}\s*gb\s*ram\s*\+\s*(\d{2,4})\s*gb\s*(?:storage|rom)\b",
        r"\b(\d{2,4})\s*gb\s*(?:internal\s*)?(?:storage|rom)\b",
        r"\b(\d{2,4})\s*gb\s*\)\s*\(\s*\d{1,2}\s*gb\s*ram\b",
        r"\b(\d{2,4})\s*gb\s*\(\s*\d{1,2}\s*gb\s*ram\s*\)",
    ]

    for pattern in patterns:

        match = re.search(pattern, text)

        if match:
            value = int(match.group(1))

            if 8 <= value <= 2048:
                return f"{value} GB"

    return ""


# ============================================================
# SMARTPHONE PATTERNS
# ============================================================

SMARTPHONE_PATTERNS = [

    r"\biphone\s*(?:[0-9]{1,2}|se\b)",

    r"\bsamsung galaxy (?:m|a|s|f|z)\s*[0-9]",
    r"\bsamsung galaxy (?:note|fold|flip)\b",

    r"\bredmi note\s*[0-9]",
    r"\bredmi [0-9]{1,2}\b",
    r"\bredmi a[0-9]",

    r"\bxiaomi mi\s*[0-9]{1,2}\b",
    r"\bxiaomi (?:12|13|14|15)\s*(?:pro|ultra|t)?\b",

    r"\bpoco (?:x|m|f|c)\s*[0-9]",

    r"\brealme (?:narzo|c\s*[0-9]|gt|[0-9])",
    r"\boppo (?:a|f|reno|k)\s*[0-9]",
    r"\bvivo (?:y|v|t|x)\s*[0-9]",

    r"\boneplus (?:[0-9]{1,2}\b|nord ce\b|nord [0-9])",
    r"\bone plus (?:[0-9]{1,2}\b|nord ce\b|nord [0-9])",

    r"\biqoo (?:z|neo|[0-9])",

    r"\bmotorola moto (?:g|e|edge|razr)",
    r"\bmoto (?:g|e|edge|razr)\s*[0-9]",

    r"\bnokia\s*(?:105|110|150|215|225|2660|2720|3310)\b",

    r"\bgoogle pixel\s*[0-9a-z]",
    r"\bnothing phone\s*(?:1|2|3|a)\b",

    r"\binfinix (?:hot|note|zero|smart)\b",
    r"\btecno (?:spark|pova|camon|phantom)\b",
    r"\blava (?:blaze|agni|yuva)\b",
]


# Known Nokia keypad/feature phone models.
# These must not enter the smartphone catalogue.

FEATURE_PHONE_PATTERNS = [
    r"\bnokia\s*(?:105|110|150|215|225|2660|2720|3310)\b",
]


# ============================================================
# ACCESSORY PRODUCT PATTERNS
# ============================================================

ACCESSORY_PRODUCT_PATTERNS = [

    # Chargers
    r"\bcharger only\b",
    r"\bcharging brick\b",
    r"\bpower adapter\b",
    r"\bcharging adapter\b",
    r"\badapter charger\b",
    r"\bcharger adapter\b",
    r"\bwall charger\b",
    r"\bfast charger\b",
    r"\bwireless charger\b",
    r"\bcar charger\b",
    r"\busb charger\b",
    r"\btype[- ]c charger\b",
    r"\b\d+\s*w\s+(?:fast\s+)?charger\b",
    r"\bcharger\b",

    # Cables
    r"\bcharging cable\b",
    r"\bdata cable\b",
    r"\busb cable\b",
    r"\blightning cable\b",
    r"\btype[- ]c cable\b",
    r"\busb[- ]c cable\b",
    r"\bcharging cord\b",
    r"\bdata sync cable\b",
    r"\botg cable\b",
    r"\bhdmi cable\b",

    # Adapters and connectors
    r"\badapter\b",
    r"\bconnector\b",
    r"\bconverter\b",
    r"\botg adapter\b",
    r"\bheadphone splitter\b",
    r"\baudio splitter\b",
    r"\bsplitter cable\b",
    r"\blightning to 3\.5\s*mm\b",
    r"\b3\.5\s*mm to\b",
    r"\bheadphone jack adapter\b",

    # Audio accessories
    r"\b(?:earphone|earbud|headphone)\s+(?:case|pouch|stand)\b",
    r"\b(?:silicone rubber\s+)?earbuds?\s+tips\b",
    r"\bearbuds?\s+replacement\s+tips\b",
    r"\breplacement\s+earbuds?\s+tips\b",
    r"\breplacement ear\s?tips\b",
    r"\bear tips\b",
    r"\breplacement earpads?\b",
    r"\breplacement ear pads?\b",
    r"\bear cushions?\b",
    r"\bheadphone cushions?\b",
    r"\bheadphone pads?\b",
    r"\bear hooks?\b",

    # Other accessories
    r"\bcarrying case\b",
    r"\bhard ?drive case\b",
    r"\blaptop sleeve\b",
    r"\blaptop bag\b",
    r"\bwatch strap\b",
    r"\bwatch band\b",
    r"\bstylus pen\b",
    r"\bmounting bracket\b",
    r"\bspare parts?\b",
    r"\breplacement parts?\b",
    r"\bextended warranty\b",
    r"\bwarranty plan\b",
    r"\bwarranty protection\b",
    r"\bcleaning kit\b",
    r"\bcleaning pen\b",
    r"\bcleaner kit\b",
    r"\bcable protector\b",
    r"\bcable organizer\b",
    r"\bwire organizer\b",
    r"\bphone mount\b",
    r"\bmobile holder\b",
]


# ============================================================
# SMARTPHONE ACCESSORY PATTERNS
# ============================================================

PHONE_CASE_PATTERNS = [

    r"\b(?:mobile|phone|back|flip|protective|bumper|silicone)\s+(?:cover|case)\b",

    r"\b(?:tempered glass|screen protector|display protector|lens protector|screen guard)\b",

    r"\b(?:mobile|phone)\s+(?:skin|holder|stand)\b",

    r"\bphone holder\b",
    r"\bphone stand\b",
    r"\bback cover\b",

    # Cases mentioning the model before the word case/cover.
    r"\b(?:hard|soft|plastic|silicone)\s+(?:plastic\s+)?case\b",
    r"\bcover\b",
    r"\bcase\b",
]


DEFINITIVE_PHONE_ACCESSORY_PATTERNS = [

    # Phone stands, holders and mounts
    r"\bmobile phone\b.*\b(?:stand|mount|holder|dock)\b",
    r"\bphone\b.*\b(?:foldable|tabletop)\b.*\b(?:stand|holder|dock)\b",

    # Repair glue
    r"\bglue\s+for\s+(?:mobile|phone)\b",
    r"\b(?:mobile|phone)\s+(?:repair\s+)?glue\b",

    # Dustproof stickers and speaker mesh
    r"\b(?:dustproof|anti[- ]dust)\b.*\b(?:sticker|mesh|protector)\b",
    r"\bspeaker\s+mesh\b",
]


# ============================================================
# AUDIO PATTERNS
# ============================================================

AUDIO_PATTERNS = [
    r"\bearbuds?\b",
    r"\bheadphones?\b",
    r"\bheadsets?\b",
    r"\bearphones?\b",
    r"\bneckbands?\b",
    r"\btws\b",
]


AUDIO_ACCESSORY_PATTERNS = [

    r"\bheadphone\s+(?:tabletop\s+)?stand\b",
    r"\bheadphone\s+holder\b",
    r"\bearphone\s+stand\b",
    r"\bearbud\s+stand\b",
    r"\bheadphone\s+mount\b",
    r"\bheadphone\s+dock\b",
]


# ============================================================
# UNSUPPORTED PRODUCTS
# ============================================================

UNSUPPORTED_PATTERNS = [

    r"\bsmart ?watch(?:es)?\b",
    r"\bfitness band\b",
    r"\bsmart band\b",

    r"\bpower ?bank\b",
    r"\bmemory card\b",
    r"\bmicro ?sd\b",
    r"\bsd card\b",
    r"\bpen ?drive\b",
    r"\busb flash drive\b",
    r"\bflash drive\b",

    r"\bexternal hard ?drive\b",
    r"\bportable ssd\b",
    r"\bsolid state drive\b",

    r"\bcomputer mouse\b",
    r"\bwireless mouse\b",
    r"\bgaming mouse\b",
    r"\bmouse pad\b",
    r"\bkeyboard\b",

    r"\bwebcam\b",
    r"\bweb camera\b",
    r"\bprinter\b",
    r"\bscanner\b",
    r"\bmonitor\b",

    r"\btelevision\b",
    r"\bled tv\b",
    r"\bsmart tv\b",
    r"\bandroid tv\b",
    r"\boled tv\b",
    r"\bqled tv\b",

    r"\bdigital camera\b",
    r"\baction camera\b",
    r"\bcamera lens\b",
    r"\bprojector\b",

    r"\brouter\b",
    r"\bmodem\b",
    r"\bwi-fi extender\b",
    r"\bextension board\b",
    r"\bsurge protector\b",

    r"\bdrawing tablet\b",
    r"\bgraphic tablet\b",
    r"\bcalculator\b",
    r"\bwalkie talkie\b",

    r"\bcar stereo\b",
    r"\bcar mount\b",
    r"\btripod\b",
    r"\bgimbal\b",
    r"\bring light\b",
    r"\bmicrophone\b",

    r"\bbattery pack\b",
    r"\balkaline batteries\b",
    r"\brechargeable batteries\b",

    r"\btoner cartridge\b",
    r"\bink cartridge\b",
    r"\bthermal paper\b",
    r"\blaminator\b",

    r"\bvr headset\b",
    r"\bvirtual reality headset\b",
    r"\bvr box\b",

    r"\bportable fan\b",
    r"\bneck fan\b",
    r"\btable fan\b",
    r"\bceiling fan\b",
]


OTHER_UNSUPPORTED_PATTERNS = [
    r"\badhesive tape\b",
    r"\bdouble sided tape\b",
    r"\bnotebook\b",
    r"\bwriting pad\b",
    r"\bstationery\b",
    r"\bdusting brush\b",
    r"\bthermal paste\b",
    r"\bwall mount\b",
    r"\bmount bracket\b",
    r"\bextension cord\b",
    r"\bpower strip\b",
    r"\bblank media\b",
    r"\bblank cd\b",
    r"\bdvd\b",
]


TABLET_PATTERNS = [
    r"^(?:samsung galaxy tab|lenovo tab|oneplus pad|xiaomi pad|redmi pad)\b",
    r"^(?:apple )?ipad\b",
    r"\bandroid tablet\b",
    r"\btablet pc\b",
]


# ============================================================
# ACCESSORY CHECK
# ============================================================

def is_accessory_only_listing(text):

    text = normalize_text(text)

    compatibility_patterns = [
        r"\bcompatible with\b",
        r"\bcompatible for\b",
        r"\breplacement for\b",
        r"\bcase for\b",
        r"\bcover for\b",
    ]

    has_compatibility = matches_any(
        text,
        compatibility_patterns,
    )

    has_accessory = matches_any(
        text,
        ACCESSORY_PRODUCT_PATTERNS,
    )

    if has_compatibility and has_accessory:
        return True

    if has_accessory:
        return True

    return False


# ============================================================
# SMARTPHONE CLASSIFICATION
# ============================================================

def is_genuine_smartphone(text):

    text = normalize_text(text)

    compatibility_patterns = [
        r"\bcompatible with\b",
        r"\bcompatible for\b",
        r"\breplacement for\b",
        r"\bcase for\b",
        r"\bcover for\b",
    ]

    if matches_any(text, compatibility_patterns):
        return False

    # Known keypad/feature phones are not smartphones.
    if matches_any(text, FEATURE_PHONE_PATTERNS):
        return False

    # Reject phone cases even when the phone model appears first.
    if matches_any(text, PHONE_CASE_PATTERNS):
        return False

    # Reject definitive phone accessories.
    if matches_any(text, DEFINITIVE_PHONE_ACCESSORY_PATTERNS):
        return False

    model_positions = [
        match.start()
        for pattern in SMARTPHONE_PATTERNS
        if (match := re.search(pattern, text))
    ]

    if not model_positions:
        return False

    accessory_positions = [
        match.start()
        for pattern in ACCESSORY_PRODUCT_PATTERNS
        if (match := re.search(pattern, text))
    ]

    first_model_position = min(model_positions)

    if accessory_positions:
        if min(accessory_positions) < first_model_position:
            return False

    phone_product_patterns = [
        r"\bsmartphone\b",
        r"\bsmart phone\b",
        r"\bmobile phone\b",
        r"\b\d+\s*gb\s*ram\b",
        r"\b\d+\s*gb\s*(?:rom|storage)\b",
        r"\b\d+\s*mah\b",
        r"\b\d+\s*mp\b",
        r"\b(?:amoled|oled|lcd)\s+display\b",
    ]

    has_phone_product_evidence = matches_any(
        text,
        phone_product_patterns,
    )

    bundle_patterns = [
        r"\bcharger included\b",
        r"\bincluded charger\b",
        r"\bwith charger\b",
        r"\bcharger in box\b",
        r"\bwith charger in box\b",
        r"\bwith travel adapter\b",
        r"\btravel adapter to be purchased separately\b",
        r"\bcomes with charger\b",
    ]

    has_bundle_language = matches_any(
        text,
        bundle_patterns,
    )

    has_accessory = matches_any(
        text,
        ACCESSORY_PRODUCT_PATTERNS,
    )

    if has_accessory:
        return has_phone_product_evidence or has_bundle_language

    return True


def is_explicit_phone_product(text):

    text = normalize_text(text)

    if is_accessory_only_listing(text):
        return False

    if matches_any(text, FEATURE_PHONE_PATTERNS):
        return False

    phone_patterns = [
        r"^(?:[a-z0-9]+\s+){0,3}smartphone\b",
        r"^(?:[a-z0-9]+\s+){0,3}smart phone\b",
        r"^(?:[a-z0-9]+\s+){0,3}mobile phone\b",
    ]

    return matches_any(text, phone_patterns)


# ============================================================
# CLASSIFICATION
# ============================================================

def classify_product(title):

    text = normalize_text(title)

    if not text:
        return "Review", "Missing product title", "missing_title"

    # 1. Tablets.
    if matches_any(text, TABLET_PATTERNS):
        return "Exclude", "Unsupported product", "tablet_product"

    # 2. Unsupported products.
    if matches_any(text, UNSUPPORTED_PATTERNS):
        return "Exclude", "Unsupported product", "unsupported_device"

    if matches_any(text, OTHER_UNSUPPORTED_PATTERNS):
        return "Exclude", "Unrelated electronics", "unrelated_product"

    # 3. Known Nokia feature phones.
    if matches_any(text, FEATURE_PHONE_PATTERNS):
        return "Exclude", "Unsupported product", "feature_phone"

    # 4. Definitive phone accessories.
    if matches_any(text, DEFINITIVE_PHONE_ACCESSORY_PATTERNS):
        return "Exclude", "Accessory", "phone_accessory"

    # 5. Phone cases and screen protection.
    if matches_any(text, PHONE_CASE_PATTERNS):
        return "Exclude", "Accessory", "phone_accessory"

    # 6. Genuine smartphones, including bundles with accessories.
    if is_genuine_smartphone(text):
        return "Keep", "Smartphone", "smartphone_model"

    # 7. Standalone accessories.
    if is_accessory_only_listing(text):
        return "Exclude", "Accessory", "standalone_accessory"

    # 8. Generic explicit phone products.
    if is_explicit_phone_product(text):
        return "Keep", "Smartphone", "explicit_smartphone"

    # 9. Audio accessories must be excluded before audio matching.
    if matches_any(text, AUDIO_ACCESSORY_PATTERNS):
        return "Exclude", "Accessory", "audio_accessory"

    # 10. Genuine audio products.
    if matches_any(text, AUDIO_PATTERNS):
        return "Keep", "Audio", "audio_product"

    # 11. Compatibility-only listings.
    if matches_any(
        text,
        [
            r"\bcompatible with\b",
            r"\bcompatible for\b",
            r"\breplacement for\b",
            r"\bcase for\b",
            r"\bcover for\b",
        ],
    ):
        return "Exclude", "Accessory", "compatibility_accessory"

    return "Review", "Uncertain product type", "manual_review"


# ============================================================
# BUILT-IN TESTS
# ============================================================

CLASSIFICATION_TESTS = [

    # Genuine smartphones
    (
        "realme Narzo 50A Prime smartphone with Charger Included",
        "Keep", "Smartphone"
    ),
    (
        "OPPO A78 5G smartphone with charger",
        "Keep", "Smartphone"
    ),
    (
        "Redmi Note 11 smartphone with 33W Charger Included",
        "Keep", "Smartphone"
    ),
    (
        "Samsung Galaxy M33 5G with Travel Adapter",
        "Keep", "Smartphone"
    ),
    (
        "Samsung Galaxy F23 Travel Adapter to be Purchased Separately",
        "Keep", "Smartphone"
    ),
    (
        "Apple iPhone 15 smartphone with USB-C cable",
        "Keep", "Smartphone"
    ),
    (
        "OnePlus Nord CE 3 Lite 5G with charger in box",
        "Keep", "Smartphone"
    ),
    (
        "Motorola Moto G54 5G smartphone",
        "Keep", "Smartphone"
    ),

    # Standalone phone accessories
    (
        "Apple 20W USB-C Power Adapter for iPhone and iPad",
        "Exclude", "Accessory"
    ),
    (
        "Mi Xiaomi 22.5W Fast USB Type C Charger Combo",
        "Exclude", "Accessory"
    ),
    (
        "Portronics Adapto 20 Type C Adapter Charger",
        "Exclude", "Accessory"
    ),
    (
        "Sounce USB 3.0 to Type-C OTG Cable",
        "Exclude", "Accessory"
    ),
    (
        "iPhone Original 20W Charger",
        "Exclude", "Accessory"
    ),
    (
        "Samsung Galaxy S23 Back Cover Case",
        "Exclude", "Accessory"
    ),
    (
        "Universal Mobile Phone Stand",
        "Exclude", "Accessory"
    ),
    (
        "Sounce Fast Phone Charging Cable Compatible for iPhone",
        "Exclude", "Accessory"
    ),
    (
        "Wayona USB Type C Fast Charger Cable for OnePlus",
        "Exclude", "Accessory"
    ),
    (
        "Original Super Fast Charging 18W Adapter for iQOO",
        "Exclude", "Accessory"
    ),
    (
        "Magnetic Wireless Charger 3 in 1",
        "Exclude", "Accessory"
    ),

    # Accessory-first listings mentioning genuine phone models
    (
        "Wayona USB Type C to USB Nylon Braided Quick Charger Cable for Smartphone Samsung Galaxy S21",
        "Exclude", "Accessory"
    ),
    (
        "Fast Quick Type C Charger for Samsung Galaxy M32 Original Mobile Charger",
        "Exclude", "Accessory"
    ),
    (
        "Frexcez 5V/4A USB Vooc Flash Power Adapter Cable Wall Charger for Oppo F11 Pro",
        "Exclude", "Accessory"
    ),

    # Additional accessory false positives
    (
        "USB Charger Oraimo Elite Dual Port",
        "Exclude", "Accessory"
    ),
    (
        "Original 18W Adapter for iQOO",
        "Exclude", "Accessory"
    ),
    (
        "Samsung Galaxy F23 5G Compatible Charger Adapter",
        "Exclude", "Accessory"
    ),
    (
        "ELV Mobile Phone Stand",
        "Exclude", "Accessory"
    ),
    (
        "Type C Charging Cable for Redmi Note 11",
        "Exclude", "Accessory"
    ),
    (
        "Replacement Earpads for Headphones",
        "Exclude", "Accessory"
    ),

    # Audio accessories
    (
        "Replacement Ear Tips for Wireless Earbuds",
        "Exclude", "Accessory"
    ),
    (
        "Silicone Rubber Earbuds Tips",
        "Exclude", "Accessory"
    ),
    (
        "Sounce Gold Plated 3.5 mm Headphone Splitter",
        "Exclude", "Accessory"
    ),
    (
        "One Plus USB Type C to 3.5mm Adapter",
        "Exclude", "Accessory"
    ),
    (
        "CASE PLUS Headphone Jack Lightning Adapter Connector",
        "Exclude", "Accessory"
    ),
    (
        "Gizga Essentials Earphone Earpod Cleaning Pen",
        "Exclude", "Accessory"
    ),
    (
        "OneAssist Extended Warranty Plan for Headphones",
        "Exclude", "Accessory"
    ),

    # Genuine audio products
    (
        "OnePlus Bullets Z2 Bluetooth Wireless Earphones",
        "Keep", "Audio"
    ),
    (
        "boAt Rockerz 450 Bluetooth Headphones",
        "Keep", "Audio"
    ),
    (
        "OnePlus Nord Buds 2r True Wireless Earbuds",
        "Keep", "Audio"
    ),
    (
        "Zebronics Zeb-Bro Earphones Phone and Tablet Compatible",
        "Keep", "Audio"
    ),
    (
        "JBL Tune 510BT Wireless Headphones",
        "Keep", "Audio"
    ),
    (
        "Redgear Cloak Gaming Headphones",
        "Keep", "Audio"
    ),
    (
        "Logitech H111 Wired Headphones",
        "Keep", "Audio"
    ),
    (
        "Kratos Thump Earphones",
        "Keep", "Audio"
    ),
    (
        "Ambrane Wired in Ear Earphones",
        "Keep", "Audio"
    ),
    (
        "Aroma NB140 Bluetooth Headset",
        "Keep", "Audio"
    ),
    (
        "Amazon Basics Bluetooth Neckband",
        "Keep", "Audio"
    ),
    (
        "HP Wired Headphones",
        "Keep", "Audio"
    ),
    (
        "WeCool TWS Wireless Earbuds",
        "Keep", "Audio"
    ),

    # Unsupported products
    (
        "Fire-Boltt Invincible Plus Smartwatch with TWS connection",
        "Exclude", "Unsupported product"
    ),
    (
        "Samsung Galaxy Tab A8 Android Tablet",
        "Exclude", "Unsupported product"
    ),
    (
        "Lenovo Tab M10 with Earphone",
        "Exclude", "Unsupported product"
    ),
    (
        "Mi 20000mAh Power Bank",
        "Exclude", "Unsupported product"
    ),
    (
        "SanDisk Ultra USB Flash Drive",
        "Exclude", "Unsupported product"
    ),
    (
        "Logitech Wireless Computer Mouse",
        "Exclude", "Unsupported product"
    ),
    (
        "Mechanical Gaming Keyboard",
        "Exclude", "Unsupported product"
    ),
    (
        "Redmi 80 cm 32 inch Android Smart LED TV",
        "Exclude", "Unsupported product"
    ),
    (
        "Irusu Monster VR Headset",
        "Exclude", "Unsupported product"
    ),
    (
        "FlexFive Portable Neck Fan",
        "Exclude", "Unsupported product"
    ),

    # Feature phones
    (
        "Nokia 105 feature phone",
        "Exclude", "Unsupported product"
    ),
    (
        "Nokia 105 Dual SIM, Keypad Mobile Phone with Wireless FM Radio",
        "Exclude", "Unsupported product"
    ),
    (
        "Nokia 150 (2020) (Black)",
        "Exclude", "Unsupported product"
    ),
    (
        "(Renewed) Nokia 105 Single SIM, Keypad Mobile Phone",
        "Exclude", "Unsupported product"
    ),

    # Phone cases mentioning phone models
    (
        "Amozo Polycarbonate Designed for Nothing Phone 1 Cover, Ultra Hybrid Crystal Clear Camera Protection",
        "Exclude", "Accessory"
    ),
    (
        "CEDO Hard Plastic Case OnePlus Nord CE 2 Lite with Rotating Ring Holder",
        "Exclude", "Accessory"
    ),

    # Headphone stands are accessories, not audio products
    (
        "UHUD CRAFTS Headphone Tabletop Stand, Wooden Headphone Holder for Gamers",
        "Exclude", "Accessory"
    ),

    # Other smartphone accessory false-positive tests
    (
        "ELV Aluminum Adjustable Mobile Phone Foldable Tabletop Stand Dock Mount",
        "Exclude", "Accessory"
    ),
    (
        "ELV Aluminium Adjustable Mobile Phone Foldable Holder Tabletop Stand",
        "Exclude", "Accessory"
    ),
    (
        "B7000 Glue for Mobile Phone 50ML",
        "Exclude", "Accessory"
    ),
    (
        "Avedia Mobile Phone Dustproof Net Stickers Speaker Mesh Anti Dust Proof Adhesive Sticker",
        "Exclude", "Accessory"
    ),
    (
        "MahadealzDesign Mobile Phone Dustproof Net Stickers Speaker Mesh Anti Dust Proof Self Adhesive Protector",
        "Exclude", "Accessory"
    ),

    # Genuine smartphones with bundled accessories must still pass
    (
        "Redmi Note 11 smartphone with 33W Charger Included",
        "Keep", "Smartphone"
    ),
    (
        "Samsung Galaxy M33 5G with Travel Adapter",
        "Keep", "Smartphone"
    ),

    # Manual review
    (
        "Unknown electronic gadget XYZ",
        "Review", "Uncertain product type"
    ),
]


def run_classification_tests():

    print("\nRunning built-in classification tests...")

    failures = []

    for title, expected_decision, expected_category in CLASSIFICATION_TESTS:

        actual = classify_product(title)

        if (
            actual[0] != expected_decision
            or actual[1] != expected_category
        ):
            failures.append({
                "title": title,
                "expected": (expected_decision, expected_category),
                "actual": (actual[0], actual[1]),
            })

    brand_tests = [
        ("Samsung Galaxy S24", "Samsung"),
        ("Redmi Note 11", "Redmi"),
        ("OnePlus Nord Buds", "OnePlus"),
        ("boAt Rockerz 450", "boAt"),
        ("Fire-Boltt Smartwatch", "Fire-Boltt"),
        ("Logitech H111 Headphones", "Logitech"),
        ("Gizga Essentials Phone Case compatible with Samsung", "Gizga Essentials"),
        ("Sounce Fast Phone Charging Cable", "Sounce"),
    ]

    for title, expected_brand in brand_tests:

        actual_brand = extract_brand(title)

        if actual_brand != expected_brand:
            failures.append({
                "title": title,
                "expected_brand": expected_brand,
                "actual_brand": actual_brand,
            })

    if failures:

        print("\nCLASSIFICATION TEST FAILURES:")

        for failure in failures:
            print(failure)

        raise RuntimeError(
            f"{len(failures)} built-in test(s) failed. "
            "Dataset processing stopped."
        )

    print(
        f"All {len(CLASSIFICATION_TESTS)} classification tests "
        f"and {len(brand_tests)} brand tests passed."
    )


# ============================================================
# PRICE PARSING
# ============================================================

def parse_price(value):

    if pd.isna(value):
        return None

    text = str(value).strip()

    if not text:
        return None

    text = text.replace(",", "")
    text = re.sub(r"[^\d.]", "", text)

    if not text:
        return None

    try:

        price = float(text)

        if price <= 0:
            return None

        return round(price, 2)

    except ValueError:
        return None


# ============================================================
# SOURCE HELPERS
# ============================================================

def safe_value(row, column, default=""):

    if not column or column not in row.index:
        return default

    value = row[column]

    if pd.isna(value):
        return default

    return value


# ============================================================
# PRODUCT CONVERSION
# ============================================================

def build_catalogue_row(row, source_index, category, brand):

    original_name = str(row["name"]).strip()

    historical_discount_price = parse_price(
        safe_value(row, "discount_price", None)
    )

    historical_actual_price = parse_price(
        safe_value(row, "actual_price", None)
    )

    historical_selling_price = (
        historical_discount_price or historical_actual_price
    )

    verification_status = (
        "historical_dataset_price"
        if historical_selling_price is not None
        else "price_missing"
    )

    subcategory = {
        "Smartphone": "Smartphone",
        "Audio": "Headphones and Earphones",
    }.get(category, category)

    return {
        "product_id": f"ELE-{int(source_index):06d}",
        "name": original_name,
        "category": category,
        "subcategory": subcategory,
        "brand": brand,
        "model": "",
        "processor": "",
        "ram": (
            extract_smartphone_ram(original_name)
            if category == "Smartphone"
            else ""
        ),
        "storage": (
            extract_smartphone_storage(original_name)
            if category == "Smartphone"
            else ""
        ),
        "display": "",
        "graphics": "",
        "operating_system": "",
        "description": "",
        "use_cases": "",
        "specs_source_url": "",
        "retailer": "Amazon India",
        "seller": "",
        "price_inr": None,
        "mrp_inr": None,
        "historical_price_inr": historical_selling_price,
        "historical_mrp_inr": historical_actual_price,
        "source_price_raw": str(
            safe_value(row, "discount_price", "")
        ),
        "source_mrp_raw": str(
            safe_value(row, "actual_price", "")
        ),
        "product_url": safe_value(row, "link", ""),
        "image_url": safe_value(row, "image", ""),
        "availability": "unknown",
        "price_checked_at": "",
        "verification_status": verification_status,
        "source_dataset": "electronics_product.csv",
        "source_row": int(source_index),
    }


# ============================================================
# PRICE REVIEW
# ============================================================

def is_suspicious_price(category, price):

    if price is None:
        return False

    if category == "Smartphone":
        return price < MIN_SMARTPHONE_PRICE

    if category == "Audio":
        return price < MIN_AUDIO_PRICE

    return False


# ============================================================
# QUALITY VALIDATION
# ============================================================

def validate_catalogue(catalogue):

    errors = []
    warnings = []

    required_columns = [
        "product_id",
        "name",
        "category",
        "brand",
        "price_inr",
        "historical_price_inr",
        "product_url",
    ]

    for column in required_columns:

        if column not in catalogue.columns:
            errors.append(f"Missing required column: {column}")

    if catalogue.empty:
        errors.append("Final catalogue is empty.")
        return errors, warnings

    if catalogue["product_id"].duplicated().any():
        errors.append("Duplicate product IDs found.")

    if catalogue["name"].isna().any():
        errors.append("Products with missing names found.")

    if catalogue["category"].isna().any():
        errors.append("Products with missing categories found.")

    invalid_categories = (
        set(catalogue["category"].dropna())
        - {"Smartphone", "Audio"}
    )

    if invalid_categories:
        errors.append(f"Unexpected categories: {invalid_categories}")

    missing_prices = catalogue["historical_price_inr"].isna().sum()

    if missing_prices:
        warnings.append(
            f"{missing_prices} products have no historical dataset price."
        )

    unidentified_brands = catalogue["brand"].eq("").sum()

    if unidentified_brands:
        warnings.append(
            f"{unidentified_brands} products have unidentified brands."
        )

    missing_urls = catalogue["product_url"].eq("").sum()

    if missing_urls:
        warnings.append(
            f"{missing_urls} products have no product URL."
        )

    return errors, warnings


# ============================================================
# MAIN PIPELINE
# ============================================================

def main():

    print("\n==========================================")
    print("       SHOPMATE AI - ELECTRONICS CLEANER")
    print("==========================================\n")

    # Run tests before processing the dataset.
    run_classification_tests()

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    print("\nLoading original dataset...")

    df = pd.read_csv(INPUT_FILE)

    required_columns = {
        "name",
        "discount_price",
        "actual_price",
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Required columns missing: {missing_columns}"
        )

    print(f"Original rows: {len(df)}")

    df = df.copy()
    df["_source_index"] = df.index

    df["original_name"] = (
        df["name"].fillna("").astype(str)
    )

    df["_normalized_name"] = (
        df["original_name"].apply(normalize_text)
    )

    decisions = df["_normalized_name"].apply(classify_product)

    df["decision"] = decisions.apply(lambda item: item[0])
    df["classification_reason"] = decisions.apply(lambda item: item[1])
    df["matched_rule"] = decisions.apply(lambda item: item[2])

    df["brand"] = df["original_name"].apply(extract_brand)

    kept = df[df["decision"] == "Keep"].copy()
    excluded = df[df["decision"] == "Exclude"].copy()
    review = df[df["decision"] == "Review"].copy()

    catalogue_rows = []

    for _, row in kept.iterrows():

        catalogue_rows.append(
            build_catalogue_row(
                row,
                row["_source_index"],
                row["classification_reason"],
                row["brand"],
            )
        )

    catalogue = pd.DataFrame(catalogue_rows)

    # --------------------------------------------------------
    # DEDUPLICATION
    # --------------------------------------------------------

    duplicates_removed = 0

    if not catalogue.empty:

        catalogue["_dedupe_key"] = (
            catalogue["category"].str.lower().str.strip()
            + "|"
            + catalogue["name"].apply(normalize_text)
        )

        before_deduplication = len(catalogue)

        catalogue = catalogue.drop_duplicates(
            subset="_dedupe_key",
            keep="first",
        ).copy()

        duplicates_removed = (
            before_deduplication - len(catalogue)
        )

        catalogue = catalogue.drop(
            columns=["_dedupe_key"]
        )

    # --------------------------------------------------------
    # SUSPICIOUS PRICE REVIEW
    # --------------------------------------------------------

    if not catalogue.empty:

        suspicious_mask = catalogue.apply(
            lambda row: is_suspicious_price(
                row["category"],
                parse_price(row["historical_price_inr"]),
            ),
            axis=1,
        )

        suspicious_products = catalogue[suspicious_mask].copy()

        if not suspicious_products.empty:

            suspicious_source_rows = set(
                suspicious_products["source_row"].astype(int)
            )

            review_source_rows = df[
                df["_source_index"].isin(suspicious_source_rows)
            ].copy()

            review_source_rows["decision"] = "Review"

            review_source_rows["classification_reason"] = (
                "Suspiciously low historical price - verify manually"
            )

            review_source_rows["matched_rule"] = "price_review"

            review = pd.concat(
                [review, review_source_rows],
                ignore_index=True,
            )

            catalogue = catalogue[~suspicious_mask].copy()

    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    errors, warnings = validate_catalogue(catalogue)

    category_counts = (
        catalogue["category"].value_counts().to_dict()
        if not catalogue.empty else {}
    )

    brand_counts = (
        catalogue["brand"]
        .replace("", pd.NA)
        .dropna()
        .value_counts()
        .head(20)
        .to_dict()
        if not catalogue.empty else {}
    )

    # --------------------------------------------------------
    # SAVE OUTPUTS
    # --------------------------------------------------------

    catalogue.to_csv(FINAL_FILE, index=False)
    excluded.to_csv(EXCLUDED_FILE, index=False)
    review.to_csv(REVIEW_FILE, index=False)

    # --------------------------------------------------------
    # QUALITY REPORT
    # --------------------------------------------------------

    report_lines = [
        "SHOPMATE AI - ELECTRONICS DATA QUALITY REPORT",
        "=" * 60,
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        "",
        f"Original dataset rows: {len(df)}",
        f"Final catalogue products: {len(catalogue)}",
        f"Excluded products: {len(excluded)}",
        f"Manual review products: {len(review)}",
        f"Duplicates removed: {duplicates_removed}",
        "",
        "FINAL CATEGORY DISTRIBUTION",
        "-" * 40,
    ]

    for category, count in category_counts.items():
        report_lines.append(f"{category}: {count}")

    report_lines.extend([
        "",
        "TOP IDENTIFIED BRANDS",
        "-" * 40,
    ])

    for brand, count in brand_counts.items():
        report_lines.append(f"{brand}: {count}")

    report_lines.extend([
        "",
        "INITIAL CLASSIFICATION REASONS",
        "-" * 40,
    ])

    for reason, count in df["classification_reason"].value_counts().items():
        report_lines.append(f"{reason}: {count}")

    report_lines.extend([
        "",
        "QUALITY WARNINGS",
        "-" * 40,
    ])

    report_lines.extend(warnings or ["No warnings."])

    report_lines.extend([
        "",
        "VALIDATION ERRORS",
        "-" * 40,
    ])

    report_lines.extend(errors or ["No validation errors."])

    report_lines.extend([
        "",
        "DATA LIMITATIONS",
        "-" * 40,
        "Electronics prices are historical dataset-provided values.",
        "Historical prices are stored separately from verified current prices.",
        "Current prices have not been independently verified.",
        "Product availability has not been independently verified.",
        "Unknown product types are placed in manual review.",
        "Suspiciously low prices are reviewed manually.",
        "Laptop data is not included in this electronics catalogue.",
    ])

    REPORT_FILE.write_text(
        "\n".join(report_lines),
        encoding="utf-8",
    )

    # --------------------------------------------------------
    # PRINT SUMMARY
    # --------------------------------------------------------

    print("\n==========================================")
    print("                RESULTS")
    print("==========================================")

    print(f"Original products : {len(df)}")
    print(f"Kept              : {len(catalogue)}")
    print(f"Excluded          : {len(excluded)}")
    print(f"Manual review     : {len(review)}")
    print(f"Duplicates removed: {duplicates_removed}")

    print("\nCategory distribution:")

    for category, count in category_counts.items():
        print(f"{category:<15} {count}")

    print("\nTop brands:")

    for brand, count in brand_counts.items():
        print(f"{brand:<20} {count}")

    print("\nValidation:")

    if errors:

        for error in errors:
            print(f"ERROR: {error}")

    else:
        print("No structural validation errors.")

    for warning in warnings:
        print(f"WARNING: {warning}")

    print("\nGenerated files:")
    print(FINAL_FILE)
    print(EXCLUDED_FILE)
    print(REVIEW_FILE)
    print(REPORT_FILE)

    print("\n==========================================")
    print("              PIPELINE COMPLETE")
    print("==========================================\n")


if __name__ == "__main__":
    main()