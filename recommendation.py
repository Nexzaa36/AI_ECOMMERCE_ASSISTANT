
import json
import re
from typing import Optional, Sequence

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


TEXT_FIELDS = [
    "name",
    "brand",
    "category",
    "subcategory",
    "model",
    "processor",
    "ram",
    "storage",
    "display",
    "graphics",
    "operating_system",
    "specs",
    "key_features",
    "best_for",
    "description",
    "use_cases",
]


class ProductRecommender:
    """Hardware-aware content-based product recommendation engine."""

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            ngram_range=(1, 2),
            max_features=50000,
            sublinear_tf=True,
            token_pattern=r"(?u)\b[\w.+-]+\b",
        )

        self.products = None
        self.product_vectors = None
        self.is_fitted = False

    @staticmethod
    def _clean_value(value) -> str:
        if value is None:
            return ""

        try:
            if pd.isna(value):
                return ""
        except (TypeError, ValueError):
            pass

        return str(value).strip()

    @staticmethod
    def _parse_specs(value) -> dict:
        """Parse the catalogue's JSON specifications safely."""

        if isinstance(value, dict):
            return value

        if value is None:
            return {}

        try:
            if pd.isna(value):
                return {}
        except (TypeError, ValueError):
            pass

        if not isinstance(value, str):
            return {}

        try:
            parsed = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return {}

        return parsed if isinstance(parsed, dict) else {}

    @classmethod
    def _flatten_specs(cls, value, prefix: str = "") -> str:
        """Turn nested JSON specifications into searchable text."""

        if isinstance(value, dict):
            parts = []

            for key, nested_value in value.items():
                label = str(key).replace("_", " ").replace("-", " ")
                nested_text = cls._flatten_specs(nested_value, label)

                if nested_text:
                    parts.append(nested_text)

            return " ".join(parts)

        if isinstance(value, list):
            return " ".join(
                cls._flatten_specs(item)
                for item in value
                if cls._flatten_specs(item)
            )

        text = cls._clean_value(value)

        if not text:
            return ""

        return f"{prefix} {text}".strip() if prefix else text

    @classmethod
    def _spec_lookup(cls, specs: dict) -> dict:
        """Flatten specification keys for structured-field extraction."""

        flattened = {}

        def walk(value):
            if not isinstance(value, dict):
                return

            for key, nested_value in value.items():
                normalized_key = re.sub(
                    r"[^a-z0-9]",
                    "",
                    str(key).lower()
                )

                if isinstance(nested_value, dict):
                    walk(nested_value)

                elif isinstance(nested_value, list):
                    flattened[normalized_key] = ", ".join(
                        str(item) for item in nested_value
                    )

                else:
                    flattened[normalized_key] = nested_value

        walk(specs)

        return flattened

    @classmethod
    def _build_product_text(cls, product: pd.Series) -> str:
        parts = []

        for field in TEXT_FIELDS:
            if field in product.index:
                raw_value = product[field]

                if field == "specs":
                    value = cls._flatten_specs(
                        cls._parse_specs(raw_value)
                    )

                    if not value:
                        value = cls._clean_value(raw_value)

                else:
                    value = cls._clean_value(raw_value)

                if value:
                    parts.append(
                        f"{field.replace('_', ' ')} {value}"
                    )

        return " ".join(parts)

    @classmethod
    def _prepare_structured_columns(
        cls,
        products: pd.DataFrame
    ) -> pd.DataFrame:
        """Populate legacy hardware columns from the new JSON specs field."""

        products = products.copy()

        if "specs" not in products.columns:
            return products

        aliases = {
            "processor": (
                "processor", "cpu", "chipset", "processor_model",
                "cpu_model", "soc", "system_on_chip",
            ),
            "ram": (
                "ram", "memory", "system_memory", "installed_ram",
                "memory_capacity",
            ),
            "storage": (
                "storage", "internal_storage", "storage_capacity",
                "ssd", "hard_drive", "rom",
            ),
            "graphics": (
                "graphics", "gpu", "graphics_card", "gpu_model",
                "graphics_processor",
            ),
            "display": (
                "display", "screen", "screen_size", "display_type",
                "resolution",
            ),
            "operating_system": (
                "operating_system", "os", "software",
            ),
        }

        parsed_specs = products["specs"].apply(cls._parse_specs)
        lookups = parsed_specs.apply(cls._spec_lookup)

        for target, possible_keys in aliases.items():
            extracted = lookups.apply(
                lambda lookup: next(
                    (
                        lookup[key]
                        for alias in possible_keys
                        for key in [
                            re.sub(r"[^a-z0-9]", "", alias.lower())
                        ]
                        if key in lookup
                        and cls._clean_value(lookup[key])
                    ),
                    "",
                )
            )

            if target not in products.columns:
                products[target] = extracted

            else:
                existing = products[target].apply(cls._clean_value)

                products[target] = existing.where(
                    existing != "",
                    extracted
                )

        
        # Extract RAM and storage from laptop and smartphone specifications.
        combined_memory_storage = lookups.apply(
            lambda lookup: cls._clean_value(
                lookup.get("memorystorage", "")
            )
        )

        smartphone_storage_ram = lookups.apply(
            lambda lookup: cls._clean_value(
                lookup.get("storageram", "")
            )
        )

        extracted_ram = combined_memory_storage.apply(
            lambda value: (
                match.group(0).strip()
                if (
                    match := re.search(
                        r"\b\d+(?:\.\d+)?\s*gb\s*ram\b",
                        value,
                        flags=re.IGNORECASE,
                    )
                )
                else ""
            )
        )

        # Extract laptop SSD/HDD storage.
        extracted_storage = combined_memory_storage.apply(
            lambda value: (
                match.group(0).strip()
                if (
                    match := re.search(
                        r"\b\d+(?:\.\d+)?\s*(?:tb|gb)\s*"
                        r"(?:nvme\s*)?(?:ssd|hdd)\b",
                        value,
                        flags=re.IGNORECASE,
                    )
                )
                else ""
            )
        )

        # Extract smartphone storage from values such as:
        # 256GB / 12GB RAM
        phone_storage = smartphone_storage_ram.apply(
            lambda value: (
                match.group(0).strip()
                if (
                    match := re.match(
                        r"\s*\d+(?:\.\d+)?\s*(?:tb|gb)\b",
                        value,
                        flags=re.IGNORECASE,
                    )
                )
                else ""
            )
        )

        # Keep existing laptop storage; use smartphone storage as fallback.
        extracted_storage = extracted_storage.where(
            extracted_storage != "",
            phone_storage
        )


        for target, extracted in (
            ("ram", extracted_ram),
            ("storage", extracted_storage),
        ):
            if target not in products.columns:
                products[target] = extracted

            else:
                existing = products[target].apply(cls._clean_value)

                products[target] = existing.where(
                    existing != "",
                    extracted
                )

        # The new catalogue uses best_for instead of use_cases.
        if "best_for" in products.columns:
            best_for = products["best_for"].apply(cls._clean_value)

            if "use_cases" not in products.columns:
                products["use_cases"] = best_for

            else:
                existing = products["use_cases"].apply(cls._clean_value)

                products["use_cases"] = existing.where(
                    existing != "",
                    best_for
                )

        return products

    def fit(self, products: pd.DataFrame):
        """Build the TF-IDF matrix from the product catalogue."""

        if products is None or products.empty:
            raise ValueError("Product catalogue is empty.")

        if "name" not in products.columns:
            raise ValueError("Product catalogue must contain name.")

        self.products = products.reset_index(drop=True).copy()

        self.products = self._prepare_structured_columns(
            self.products
        )

        product_texts = self.products.apply(
            self._build_product_text,
            axis=1
        )

        if not product_texts.str.strip().any():
            raise ValueError("No usable product text was found.")

        self.product_vectors = self.vectorizer.fit_transform(
            product_texts
        )

        self.is_fitted = True

        return self

    # ========================================================
    # REQUIREMENT DETECTION
    # ========================================================

    @staticmethod
    def _is_minimum_requirement(
        text: str,
        start: int,
        end: int
    ) -> bool:
        """Detect whether a specification is expressed as a minimum."""

        before = text[max(0, start - 50):start]
        after = text[end:min(len(text), end + 50)]

        minimum_before = re.search(
            r"\b(?:at\s+least|atleast|minimum(?:\s+of)?|min\.?|>=)\s*$",
            before,
        )

        minimum_after = re.match(
            r"\s*(?:\+|or\s+more\b|or\s+above\b|or\s+higher\b|"
            r"or\s+greater\b|and\s+above\b|minimum\b)",
            after,
        )

        return bool(minimum_before or minimum_after)

    @staticmethod
    def _extract_requirements(query: str) -> dict:
        """Extract explicit hardware requirements from a query."""

        text = query.lower()

        requirements = {
            "processor_family": None,
            "ram": None,
            "ram_mode": "exact",
            "storage": None,
            "gpu_model": None,
            "gaming": bool(
                re.search(r"\b(gaming|game|gamer)\b", text)
            ),
        }

        # PROCESSOR REQUIREMENTS

        ryzen_match = re.search(
            r"\bryzen\s*([3579])\b",
            text
        )

        if ryzen_match:
            requirements["processor_family"] = (
                f"ryzen {ryzen_match.group(1)}"
            )

        if requirements["processor_family"] is None:
            intel_match = re.search(
                r"\bcore\s*(i[3579]|[3579])\b",
                text
            )

            if intel_match:
                level = intel_match.group(1).replace("i", "")

                requirements["processor_family"] = (
                    f"core i{level}"
                )

        # RAM REQUIREMENTS

        ram_match = re.search(
            r"\b(\d{1,3})\s*gb"
            r"(?:\s*ddr[345])?"
            r"\s*(?:(?:\+|or\s+more|or\s+above|or\s+higher|"
            r"or\s+greater|and\s+above|minimum)\s*)?"
            r"(?:ram|memory)\b"
            r"|"
            r"\b(\d{1,3})\s*gb"
            r"\s*(?:(?:\+|or\s+more|or\s+above|or\s+higher|"
            r"or\s+greater|and\s+above|minimum)\s*)?"
            r"(?:ram|memory)\b",
            text
        )

        if ram_match:
            requested_ram = (
                ram_match.group(1) or ram_match.group(2)
            )

            requirements["ram"] = int(requested_ram)

            requirements["ram_mode"] = (
                "minimum"
                if ProductRecommender._is_minimum_requirement(
                    text,
                    ram_match.start(),
                    ram_match.end()
                )
                or re.search(
                    r"\b(?:or\s+more|or\s+above|or\s+higher|"
                    r"or\s+greater|and\s+above|minimum)\b|\+",
                    ram_match.group(0),
                )
                else "exact"
            )

        # GPU REQUIREMENTS

        gpu_match = re.search(
            r"\b(?:nvidia\s+)?"
            r"(rtx|gtx)\s*[- ]?(\d{3,4})\b",
            text
        )

        if gpu_match:
            requirements["gpu_model"] = (
                f"{gpu_match.group(1)} "
                f"{gpu_match.group(2)}"
            )

        # STORAGE REQUIREMENTS

        storage_match = re.search(
            r"\b(\d+(?:\.\d+)?)\s*(tb|gb)"
            r"\s*(?:(?:\+|or\s+more|or\s+above|or\s+higher|"
            r"or\s+greater|and\s+above|minimum)\s*)?"
            r"(ssd|hdd|storage)\b"
            r"(?:\s*(?:\+|or\s+more|or\s+above|or\s+higher|"
            r"or\s+greater|and\s+above|minimum)\b)?"
            r"|"
            r"\b(ssd|hdd)\s*"
            r"(\d+(?:\.\d+)?)\s*(tb|gb)"
            r"(?:\s*(?:\+|or\s+more|or\s+above|or\s+higher|"
            r"or\s+greater|and\s+above|minimum)\b)?",
            text
        )

        if storage_match:
            if storage_match.group(1):
                amount = float(storage_match.group(1))
                unit = storage_match.group(2)
                storage_type = storage_match.group(3)

            else:
                storage_type = storage_match.group(4)
                amount = float(storage_match.group(5))
                unit = storage_match.group(6)

            capacity_gb = (
                amount * 1024 if unit == "tb" else amount
            )

            is_minimum = (
                ProductRecommender._is_minimum_requirement(
                    text,
                    storage_match.start(),
                    storage_match.end()
                )
                or re.search(
                    r"\b(?:or\s+more|or\s+above|or\s+higher|"
                    r"or\s+greater|and\s+above|minimum)\b|\+",
                    storage_match.group(0),
                )
            )

            requirements["storage"] = {
                "capacity_gb": int(capacity_gb),
                "type": (
                    storage_type
                    if storage_type in ("ssd", "hdd")
                    else None
                ),
                "mode": "minimum" if is_minimum else "exact",
            }

        return requirements

    # ========================================================
    # RAM PARSING
    # ========================================================

    @staticmethod
    def _get_ram_amount(value) -> Optional[int]:
        """Extract numeric RAM capacity from product specifications."""

        if pd.isna(value):
            return None

        match = re.search(
            r"\b(\d{1,3})\s*gb\b",
            str(value).lower()
        )

        if match:
            return int(match.group(1))

        return None

    @classmethod
    def _matches_ram(
        cls,
        value,
        requested_ram: int,
        mode: str
    ) -> bool:
        """Match exact RAM capacity or a minimum RAM capacity."""

        actual_ram = cls._get_ram_amount(value)

        if actual_ram is None:
            return False

        if mode == "minimum":
            return actual_ram >= requested_ram

        return actual_ram == requested_ram

    # ========================================================
    # STORAGE PARSING
    # ========================================================

    @staticmethod
    def _parse_storage_components(value) -> list:
        """Extract individual storage capacities and drive types."""

        if pd.isna(value):
            return []

        text = str(value).lower()

        pattern = re.compile(
            r"(?<![\w.])(\d+(?:\.\d+)?)\s*(tb|gb)\s*(ssd|hdd)?\b"
            r"|"
            r"\b(ssd|hdd)\s*(\d+(?:\.\d+)?)\s*(tb|gb)\b"
        )

        components = []

        for match in pattern.finditer(text):
            if match.group(1):
                amount = float(match.group(1))
                unit = match.group(2)
                storage_type = match.group(3)

            else:
                storage_type = match.group(4)
                amount = float(match.group(5))
                unit = match.group(6)

            capacity_gb = (
                amount * 1024 if unit == "tb" else amount
            )

            components.append({
                "capacity_gb": int(capacity_gb),
                "type": storage_type,
            })

        return components

    @classmethod
    def _matches_storage(
        cls,
        value,
        requirement: dict
    ) -> bool:
        """Match exact or minimum storage capacity and optional drive type."""

        components = cls._parse_storage_components(value)

        if not components:
            return False

        requested_capacity = requirement["capacity_gb"]
        requested_type = requirement["type"]
        mode = requirement.get("mode", "exact")

        def capacity_matches(actual_capacity: int) -> bool:
            if mode == "minimum":
                return actual_capacity >= requested_capacity

            return actual_capacity == requested_capacity

        if requested_type:
            return any(
                capacity_matches(component["capacity_gb"])
                for component in components
                if component["type"] == requested_type
            )

        total_capacity = sum(
            component["capacity_gb"]
            for component in components
        )

        return capacity_matches(total_capacity)

    # ========================================================
    # GPU MATCHING
    # ========================================================

    @staticmethod
    def _has_dedicated_graphics(value) -> bool:
        """Identify dedicated graphics."""

        if pd.isna(value):
            return False

        text = str(value).lower()

        dedicated_keywords = [
            "geforce",
            "rtx",
            "gtx",
            "radeon rx",
            "arc",
            "quadro",
            "radeon pro",
        ]

        return any(
            keyword in text
            for keyword in dedicated_keywords
        )

    @staticmethod
    def _matches_gpu(value, requested_gpu: str) -> bool:
        """Check whether a product contains the exact requested GPU model."""

        if pd.isna(value):
            return False

        text = str(value).lower()

        match = re.search(
            r"\b(rtx|gtx)\s*[- ]?(\d{3,4})\b",
            text
        )

        if not match:
            return False

        actual_gpu = (
            f"{match.group(1)} {match.group(2)}"
        )

        return actual_gpu == requested_gpu

    # ========================================================
    # HARDWARE FILTERING
    # ========================================================

    def _filter_hardware_requirements(
        self,
        candidate_indices: list,
        requirements: dict,
    ) -> list:
        """Apply hard filters for explicitly requested specifications."""

        candidates = self.products.loc[candidate_indices]

        processor_family = requirements["processor_family"]

        if processor_family:
            if "processor" not in candidates.columns:
                return []

            candidates = candidates[
                candidates["processor"]
                .fillna("")
                .astype(str)
                .str.lower()
                .str.contains(
                    processor_family,
                    regex=False
                )
            ]

        requested_ram = requirements["ram"]

        if requested_ram is not None:
            if "ram" not in candidates.columns:
                return []

            ram_mode = requirements.get("ram_mode", "exact")

            candidates = candidates[
                candidates["ram"].apply(
                    lambda value: self._matches_ram(
                        value,
                        requested_ram,
                        ram_mode,
                    )
                )
            ]

        requested_gpu = requirements["gpu_model"]

        if requested_gpu:
            if "graphics" not in candidates.columns:
                return []

            candidates = candidates[
                candidates["graphics"].apply(
                    lambda value: self._matches_gpu(
                        value,
                        requested_gpu
                    )
                )
            ]

        requested_storage = requirements["storage"]

        if requested_storage:
            if "storage" not in candidates.columns:
                return []

            candidates = candidates[
                candidates["storage"].apply(
                    lambda value: self._matches_storage(
                        value,
                        requested_storage
                    )
                )
            ]

        return candidates.index.tolist()

    # ========================================================
    # USE-CASE PREFERENCE DETECTION
    # ========================================================

    @staticmethod
    def _extract_use_case_preferences(query: str) -> dict:
        """Detect use cases requested in natural language."""

        text = query.lower()

        light_gaming = bool(
            re.search(
                r"\b(light gaming|casual gaming|casual games|"
                r"light games|games casually)\b",
                text
            )
        )

        return {
            "programming": bool(
                re.search(
                    r"\b(programming|programmer|coding|developer|development)\b",
                    text
                )
            ),
            "multitasking": bool(
                re.search(r"\b(multitasking|multi-tasking)\b", text)
            ),
            "gaming": bool(
                re.search(r"\b(gaming|game|gamer)\b", text)
            ),
            "light_gaming": light_gaming,
        }

    # ========================================================
    # RAM SUITABILITY
    # ========================================================

    @classmethod
    def _get_ram_suitability_score(cls, value) -> float:
        """Estimate suitability based on available RAM."""

        ram = cls._get_ram_amount(value)

        if ram is None:
            return 0.0

        if ram >= 32:
            return 1.0

        if ram >= 16:
            return 0.90

        if ram >= 8:
            return 0.55

        return 0.20

    # ========================================================
    # PROGRAMMING SUITABILITY
    # ========================================================

    @staticmethod
    def _get_programming_storage_score(value) -> float:
        """Estimate storage suitability for software development."""

        if pd.isna(value):
            return 0.0

        text = str(value).lower()

        if "nvme" in text:
            drive_score = 1.0

        elif "ssd" in text:
            drive_score = 0.90

        elif "hdd" in text:
            drive_score = 0.35

        else:
            drive_score = 0.55

        capacity_match = re.search(
            r"\b(\d+(?:\.\d+)?)\s*(tb|gb)\b",
            text,
        )

        if not capacity_match:
            capacity_score = 0.65

        else:
            capacity = float(capacity_match.group(1))

            if capacity_match.group(2) == "tb":
                capacity *= 1024

            if capacity >= 1024:
                capacity_score = 1.0

            elif capacity >= 512:
                capacity_score = 0.90

            elif capacity >= 256:
                capacity_score = 0.70

            else:
                capacity_score = 0.40

        return drive_score * 0.65 + capacity_score * 0.35

    @staticmethod
    def _get_programming_suitability_score(
        processor_score: float,
        ram_score: float,
        storage_score: float = 0.50,
    ) -> float:
        """Estimate laptop suitability for programming."""

        return (
            processor_score * 0.50
            + ram_score * 0.35
            + storage_score * 0.15
        )

    # ========================================================
    # PROCESSOR SUITABILITY
    # ========================================================

    @staticmethod
    def _get_processor_score(value) -> float:
        """Estimate processor suitability using family and generation."""

        if pd.isna(value):
            return 0.0

        text = str(value).lower()

        if "celeron" in text or "atom" in text:
            return 0.15

        if "pentium" in text:
            return 0.25

        ultra = re.search(r"\bultra\s*([579])\b", text)

        if ultra:
            return {
                "5": 0.75,
                "7": 0.88,
                "9": 0.98,
            }[ultra.group(1)]

        intel = re.search(r"\b(?:core\s*)?i([3579])\b", text)

        if intel:
            tier = {
                "3": 0.40,
                "5": 0.60,
                "7": 0.78,
                "9": 0.90,
            }[intel.group(1)]

            model = re.search(r"\bi[3579]\s*(\d{3,5})", text)

            if not model:
                return 0.50

            number = model.group(1)

            if number.startswith(("10", "11", "12", "13", "14")):
                generation = int(number[:2])

            else:
                generation = int(number[0])

            generation_scores = {
                3: 0.25,
                4: 0.30,
                5: 0.35,
                6: 0.40,
                7: 0.45,
                8: 0.50,
                9: 0.55,
                10: 0.65,
                11: 0.72,
                12: 0.82,
                13: 0.90,
                14: 0.95,
            }

            generation_score = generation_scores.get(
                generation,
                0.50
            )

            return tier * 0.45 + generation_score * 0.55

        ryzen = re.search(r"\bryzen\s*([3579])\b", text)

        if ryzen:
            tier = {
                "3": 0.40,
                "5": 0.62,
                "7": 0.80,
                "9": 0.92,
            }[ryzen.group(1)]

            model = re.search(
                r"\bryzen\s*[3579]\s+(\d{4,5})",
                text
            )

            if not model:
                return 0.50

            generation = int(model.group(1)[0])

            generation_scores = {
                3: 0.35,
                4: 0.45,
                5: 0.60,
                6: 0.70,
                7: 0.82,
                8: 0.90,
                9: 0.95,
            }

            generation_score = generation_scores.get(
                generation,
                0.50
            )

            return tier * 0.45 + generation_score * 0.55

        return 0.30

    # ========================================================
    # GRAPHICS SUITABILITY
    # ========================================================

    @staticmethod
    def _get_graphics_score(value) -> float:
        """Estimate graphics suitability using GPU family and model."""

        if pd.isna(value):
            return 0.0

        text = str(value).lower()

        rtx = re.search(r"\brtx\s*(\d{4})\b", text)

        if rtx:
            model = int(rtx.group(1))

            rtx_scores = {
                2050: 0.42,
                2060: 0.50,
                2070: 0.58,
                2080: 0.65,
                3050: 0.55,
                3060: 0.65,
                3070: 0.72,
                3080: 0.80,
                3090: 0.85,
                4050: 0.70,
                4060: 0.80,
                4070: 0.88,
                4080: 0.96,
                4090: 1.00,
            }

            return rtx_scores.get(model, 0.45)

        gtx = re.search(r"\bgtx\s*(\d{3,4})\b", text)

        if gtx:
            model = int(gtx.group(1))

            gtx_scores = {
                1050: 0.25,
                1060: 0.32,
                1070: 0.40,
                1080: 0.45,
                1650: 0.42,
                1660: 0.50,
            }

            return gtx_scores.get(model, 0.30)

        gt = re.search(r"\bgt\s*(\d{3,4})(?:m)?\b", text)

        if gt:
            model = int(gt.group(1))

            if model >= 700:
                return 0.18

            elif model >= 600:
                return 0.12

            return 0.08

        if re.search(r"\bmx\d+\b", text):
            return 0.20

        if "radeon rx" in text:
            return 0.50

        if "intel arc" in text:
            return 0.55

        if "integrated" in text:
            return 0.10

        return 0.0

    @staticmethod
    def _get_light_gaming_graphics_score(value) -> float:
        """Estimate GPU suitability for casual and light gaming."""

        if pd.isna(value):
            return 0.0

        text = str(value).lower()

        rtx = re.search(r"\brtx\s*(\d{4})\b", text)

        if rtx:
            model = int(rtx.group(1))

            scores = {
                2050: 0.95,
                2060: 0.90,
                2070: 0.75,
                2080: 0.65,
                3050: 1.00,
                3060: 0.90,
                3070: 0.75,
                3080: 0.60,
                3090: 0.50,
                4050: 0.95,
                4060: 0.80,
                4070: 0.65,
                4080: 0.45,
                4090: 0.35,
            }

            return scores.get(model, 0.60)

        gtx = re.search(r"\bgtx\s*(\d{3,4})\b", text)

        if gtx:
            model = int(gtx.group(1))

            scores = {
                1050: 0.65,
                1060: 0.85,
                1070: 0.75,
                1080: 0.65,
                1650: 0.95,
                1660: 0.90,
            }

            return scores.get(model, 0.60)

        gt = re.search(r"\bgt\s*(\d{3,4})(?:m)?\b", text)

        if gt:
            return 0.35

        if re.search(r"\bmx\d+\b", text):
            return 0.45

        if "radeon rx" in text:
            return 0.75

        if "intel arc" in text:
            return 0.75

        if "integrated" in text:
            return 0.25

        return 0.0

    # ========================================================
    # STRUCTURED PREFERENCE SCORING
    # ========================================================

    def _calculate_preference_scores(
        self,
        product: pd.Series,
        preferences: dict,
    ) -> dict:
        """Calculate use-case and hardware suitability scores."""

        use_cases = str(
            product.get("use_cases", "")
        ).lower()

        processor_score = self._get_processor_score(
            product.get("processor", "")
        )

        ram_score = self._get_ram_suitability_score(
            product.get("ram", "")
        )

        graphics_score = self._get_graphics_score(
            product.get("graphics", "")
        )

        light_gaming_graphics_score = (
            self._get_light_gaming_graphics_score(
                product.get("graphics", "")
            )
        )

        use_case_scores = []
        hardware_scores = []

        if preferences["programming"]:
            storage_score = self._get_programming_storage_score(
                product.get("storage", "")
            )

            programming_score = (
                self._get_programming_suitability_score(
                    processor_score,
                    ram_score,
                    storage_score,
                )
            )

            if re.search(
                r"\b(programming|developer|development|workstation)\b",
                use_cases,
            ):
                programming_fit_score = 1.0

            elif "gaming" in use_cases:
                programming_fit_score = 0.65

            else:
                programming_fit_score = 0.80

            use_case_scores.append(programming_fit_score)
            hardware_scores.append(programming_score)

        if preferences["multitasking"]:
            multitasking_label = (
                1.0 if "multitasking" in use_cases else 0.0
            )

            use_case_scores.append(multitasking_label)
            hardware_scores.append(ram_score)

        if preferences["gaming"]:
            gaming_label = (
                1.0 if "gaming" in use_cases else 0.0
            )

            use_case_scores.append(gaming_label)

            if preferences["light_gaming"]:
                hardware_scores.append(
                    light_gaming_graphics_score
                )

            else:
                hardware_scores.append(graphics_score)

        if not use_case_scores:
            return {
                "use_case_score": 0.0,
                "hardware_suitability_score": 0.0,
                "preference_score": 0.0,
            }

        use_case_score = (
            sum(use_case_scores) / len(use_case_scores)
        )

        hardware_score = (
            sum(hardware_scores) / len(hardware_scores)
        )

        preference_score = (
            use_case_score * 0.5
            + hardware_score * 0.5
        )

        return {
            "use_case_score": use_case_score,
            "hardware_suitability_score": hardware_score,
            "preference_score": preference_score,
        }

    # ========================================================
    # RECOMMENDATION STRENGTH
    # ========================================================

    @staticmethod
    def _get_recommendation_strength(
        scores: pd.Series,
    ) -> list:
        """Classify recommendation strength relative to returned results."""

        if scores.empty:
            return []

        if len(scores) == 1:
            return ["Only result"]

        if scores.nunique() == 1:
            return ["Similar match"] * len(scores)

        percentiles = scores.rank(
            method="average",
            pct=True,
            ascending=True,
        )

        strengths = []

        for percentile in percentiles:
            if percentile >= 0.80:
                strengths.append("Strong match")

            elif percentile >= 0.50:
                strengths.append("Good match")

            elif percentile >= 0.20:
                strengths.append("Moderate match")

            else:
                strengths.append("Lower match")

        return strengths

    def _generate_recommendation_reason(
        self,
        product: pd.Series,
        query: str,
        preferences: dict,
        requirements: dict,
        similarity_score: float,
    ) -> str:
        """Generate a human-readable explanation for a recommendation."""

        reasons = []

        if requirements.get("processor_family"):
            reasons.append(
                f"Matches your requested "
                f"{requirements['processor_family']} processor."
            )

        if requirements.get("ram") is not None:
            ram_mode = requirements.get("ram_mode", "exact")

            ram_label = (
                "at least" if ram_mode == "minimum" else "exactly"
            )

            reasons.append(
                f"Matches your {ram_label} "
                f"{requirements['ram']}GB RAM requirement."
            )

        if requirements.get("gpu_model"):
            reasons.append(
                f"Matches your requested "
                f"{requirements['gpu_model'].upper()} graphics."
            )

        if requirements.get("storage"):
            storage = requirements["storage"]
            capacity = storage["capacity_gb"]
            storage_type = storage.get("type")

            capacity_label = (
                f"{capacity / 1024:g}TB"
                if capacity >= 1024 and capacity % 1024 == 0
                else f"{capacity}GB"
            )

            if storage_type:
                reasons.append(
                    f"Matches your {capacity_label} "
                    f"{storage_type.upper()} storage requirement."
                )

            else:
                reasons.append(
                    f"Matches your {capacity_label} storage requirement."
                )

        if preferences.get("programming"):
            processor = self._clean_value(
                product.get("processor", "")
            )

            ram = self._clean_value(
                product.get("ram", "")
            )

            processor_score = self._get_processor_score(processor)

            ram_score = self._get_ram_suitability_score(ram)

            storage_score = self._get_programming_storage_score(
                product.get("storage", "")
            )

            programming_score = (
                self._get_programming_suitability_score(
                    processor_score,
                    ram_score,
                    storage_score,
                )
            )

            if programming_score >= 0.75:
                reasons.append(
                    "Strong processor, RAM, and storage "
                    "combination for programming."
                )

            elif programming_score >= 0.50:
                reasons.append(
                    "Offers a reasonable hardware combination "
                    "for programming."
                )

            else:
                reasons.append(
                    "Considered for programming based on "
                    "available hardware specifications."
                )

        if preferences.get("multitasking"):
            ram = self._clean_value(product.get("ram", ""))

            ram_score = self._get_ram_suitability_score(ram)

            if ram_score >= 0.90:
                reasons.append(
                    f"{ram} RAM provides good capacity for multitasking."
                )

            elif ram_score >= 0.55:
                reasons.append(
                    f"{ram} RAM supports everyday multitasking."
                )

            else:
                reasons.append(
                    "RAM capacity may be more suitable for "
                    "lighter multitasking."
                )

        if preferences.get("gaming"):
            graphics = self._clean_value(
                product.get("graphics", "")
            )

            if preferences.get("light_gaming"):
                graphics_score = (
                    self._get_light_gaming_graphics_score(graphics)
                )

            else:
                graphics_score = self._get_graphics_score(graphics)

            if graphics_score >= 0.70:
                reasons.append(
                    f"{graphics} offers strong graphics suitability "
                    "for the requested gaming use."
                )

            elif graphics_score >= 0.40:
                reasons.append(
                    f"{graphics} offers moderate graphics suitability "
                    "for gaming."
                )

            elif graphics:
                reasons.append(
                    f"Graphics configuration: {graphics}."
                )

            else:
                reasons.append(
                    "Gaming suitability is limited by missing "
                    "graphics information."
                )

        if similarity_score >= 0.30:
            reasons.append(
                "Also has strong textual relevance to your search."
            )

        elif similarity_score > 0:
            reasons.append(
                "Also matches some details in your search."
            )

        if not reasons:
            reasons.append(
                "Recommended based on overall product relevance "
                "to your search."
            )

        return " ".join(reasons)

    # ========================================================
    # RECOMMENDATION DIVERSITY (MMR)
    # ========================================================

    def _select_diverse_recommendations(
        self,
        ranked: pd.DataFrame,
        top_k: int,
        diversity_weight: float = 0.20,
    ) -> pd.DataFrame:
        """Select relevant products while reducing near-duplicates."""

        if ranked.empty or top_k <= 0:
            return ranked.head(0)

        if len(ranked) <= top_k:
            return ranked.head(top_k)

        if not 0 <= diversity_weight <= 1:
            raise ValueError(
                "diversity_weight must be between 0 and 1."
            )

        candidate_indices = ranked[
            "catalogue_index"
        ].tolist()

        relevance = ranked[
            "recommendation_score"
        ].astype(float)

        min_score = relevance.min()
        max_score = relevance.max()

        if max_score > min_score:
            relevance = (
                (relevance - min_score)
                / (max_score - min_score)
            )

        else:
            relevance = pd.Series(
                1.0,
                index=ranked.index,
            )

        relevance = relevance.tolist()

        selected_positions = []
        remaining_positions = list(range(len(ranked)))

        while remaining_positions and len(selected_positions) < top_k:

            if not selected_positions:
                best_position = max(
                    remaining_positions,
                    key=lambda position: relevance[position],
                )

            else:
                selected_catalogue_indices = [
                    candidate_indices[position]
                    for position in selected_positions
                ]

                remaining_catalogue_indices = [
                    candidate_indices[position]
                    for position in remaining_positions
                ]

                similarities = cosine_similarity(
                    self.product_vectors[
                        remaining_catalogue_indices
                    ],
                    self.product_vectors[
                        selected_catalogue_indices
                    ],
                )

                max_similarities = similarities.max(axis=1)

                mmr_scores = {}

                for index, position in enumerate(remaining_positions):
                    relevance_score = relevance[position]
                    diversity_penalty = max_similarities[index]

                    mmr_scores[position] = (
                        (1 - diversity_weight) * relevance_score
                        - diversity_weight * diversity_penalty
                    )

                best_position = max(
                    remaining_positions,
                    key=lambda position: mmr_scores[position],
                )

            selected_positions.append(best_position)
            remaining_positions.remove(best_position)

        return ranked.iloc[selected_positions]

    # ========================================================
    # QUERY NORMALIZATION
    # ========================================================

    @staticmethod
    def _normalize_search_query(query: str) -> str:
        """Normalize common category plurals without changing the original query."""

        search_query = query.lower()

        plural_aliases = {
            "phones": "phone",
            "smartphones": "smartphone",
            "laptops": "laptop",
            "headphones": "headphone",
            "earphones": "earphone",
            "earbuds": "earbud",
        }

        for plural, singular in plural_aliases.items():
            search_query = re.sub(
                rf"\b{plural}\b",
                singular,
                search_query,
            )

        return search_query

    @staticmethod
    def _remove_structured_ram_requirement(
        query: str,
        requirements: dict,
    ) -> str:
        """
        Remove an already-extracted RAM requirement from the TF-IDF query.

        The original query remains available for hardware filtering,
        preference detection, and recommendation explanations.
        """

        search_query = query.lower()

        if requirements.get("ram") is None:
            return search_query

        patterns = [
            r"\b(?:with\s+)?at\s+least\s+\d{1,3}\s*gb"
            r"(?:\s*ddr[345])?\s*(?:ram|memory)\b",

            r"\b(?:with\s+)?minimum(?:\s+of)?\s+\d{1,3}\s*gb"
            r"(?:\s*ddr[345])?\s*(?:ram|memory)\b",

            r"\b(?:with\s+)?exactly\s+\d{1,3}\s*gb"
            r"(?:\s*ddr[345])?\s*(?:ram|memory)\b",

            r"\b(?:with\s+)?\d{1,3}\s*gb"
            r"(?:\s*ddr[345])?\s*(?:ram|memory)\s*"
            r"(?:\+|or\s+more|or\s+above|or\s+higher|"
            r"or\s+greater|and\s+above)\b",

            r"\b(?:with\s+)?\d{1,3}\s*gb"
            r"(?:\s*ddr[345])?\s*(?:ram|memory)\b",
        ]

        for pattern in patterns:
            search_query = re.sub(
                pattern,
                " ",
                search_query,
                flags=re.IGNORECASE,
            )

        search_query = re.sub(
            r"\s+",
            " ",
            search_query,
        ).strip()

        return search_query or query.lower()

    # ========================================================
    # MAIN RECOMMENDATION METHOD
    # ========================================================

    def recommend(
        self,
        query: str,
        top_k: int = 10,
        candidate_indices: Optional[Sequence[int]] = None,
        min_similarity: float = 0.0,
    ) -> pd.DataFrame:
        """Return diverse recommendations using TF-IDF and structured scoring."""

        if not self.is_fitted:
            raise RuntimeError(
                "Call fit() before requesting recommendations."
            )

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        if not 0 <= min_similarity <= 1:
            raise ValueError(
                "min_similarity must be between 0 and 1."
            )

        query = query.strip()

        requirements = self._extract_requirements(query)

        preferences = self._extract_use_case_preferences(query)

        # CANDIDATE INDICES

        if candidate_indices is None:
            indices = list(range(len(self.products)))

        else:
            indices = list(dict.fromkeys(
                int(index)
                for index in candidate_indices
                if 0 <= int(index) < len(self.products)
            ))

        if not indices:
            return pd.DataFrame()

        # HARDWARE FILTERING

        indices = self._filter_hardware_requirements(
            indices,
            requirements,
        )

        if not indices:
            return pd.DataFrame()

        # TF-IDF COSINE SIMILARITY

        search_query = self._normalize_search_query(query)

        # Remove structured RAM requirements from text similarity.
        # The original query has already been used for RAM filtering.
        search_query = self._remove_structured_ram_requirement(
            search_query,
            requirements,
        )

        query_vector = self.vectorizer.transform(
            [search_query]
        )

        similarities = cosine_similarity(
            query_vector,
            self.product_vectors,
        ).flatten()

        ranked = pd.DataFrame({
            "catalogue_index": indices,
            "similarity_score": similarities[indices],
        })

        ranked = ranked[
            ranked["similarity_score"] >= min_similarity
        ]

        if ranked.empty:
            return pd.DataFrame()

        # STRUCTURED PREFERENCE SCORES

        has_preferences = any(preferences.values())

        if has_preferences:
            preference_results = []

            for index in ranked["catalogue_index"]:
                product = self.products.iloc[index]

                scores = self._calculate_preference_scores(
                    product,
                    preferences,
                )

                preference_results.append(scores)

            preference_scores = pd.DataFrame(
                preference_results,
                index=ranked.index,
            )

            ranked = pd.concat(
                [ranked, preference_scores],
                axis=1,
            )

            ranked["recommendation_score"] = (
                ranked["similarity_score"] * 0.50
                + ranked["use_case_score"] * 0.30
                + ranked["hardware_suitability_score"] * 0.20
            )

        else:
            ranked["use_case_score"] = 0.0
            ranked["hardware_suitability_score"] = 0.0
            ranked["preference_score"] = 0.0

            ranked["recommendation_score"] = (
                ranked["similarity_score"]
            )

        # REMOVE IRRELEVANT RESULTS

        
        # REMOVE IRRELEVANT RESULTS

        if has_preferences:
            ranked = ranked[
                (ranked["similarity_score"] > 0)
                | (ranked["preference_score"] > 0)
            ]

        # Without explicit use-case preferences, retain candidates
        # already filtered by category, budget and hardware.
        # Zero similarity products remain eligible as fallback matches.

        if ranked.empty:
            return pd.DataFrame()


        # INITIAL RANKING

        ranked = ranked.sort_values(
            by=[
                "recommendation_score",
                "similarity_score",
            ],
            ascending=False,
        )

        # RECOMMENDATION DIVERSITY (MMR)

        ranked = self._select_diverse_recommendations(
            ranked,
            top_k=top_k,
            diversity_weight=0.20,
        )

        # BUILD FINAL RESULTS

        result = self.products.iloc[
            ranked["catalogue_index"].tolist()
        ].copy()

        result["similarity_score"] = (
            ranked["similarity_score"].to_numpy()
        )

        result["use_case_score"] = (
            ranked["use_case_score"].to_numpy()
        )

        result["hardware_suitability_score"] = (
            ranked["hardware_suitability_score"].to_numpy()
        )

        result["preference_score"] = (
            ranked["preference_score"].to_numpy()
        )

        result["recommendation_score"] = (
            ranked["recommendation_score"].to_numpy()
        )

        # RECOMMENDATION STRENGTH

        result["recommendation_strength"] = (
            self._get_recommendation_strength(
                result["recommendation_score"]
            )
        )

        # GENERATE RECOMMENDATION EXPLANATIONS

        result["recommendation_reason"] = [
            self._generate_recommendation_reason(
                product=product,
                query=query,
                preferences=preferences,
                requirements=requirements,
                similarity_score=similarity_score,
            )
            for (_, product), similarity_score in zip(
                result.iterrows(),
                result["similarity_score"],
            )
        ]

        return result.reset_index(drop=True)
