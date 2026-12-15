import csv
from .demo_assets import catalog_image
import random

from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

CATALOG_DIR = (
    ROOT / "data" / "evaluation" / "catalog_test"
)

GROUND_TRUTH = CATALOG_DIR / "ground_truth.csv"

SEED = 401


STYLE_DISTRIBUTION = {
    "Classic": 10,
    "Elegant": 8,
    "Romantic": 6,
    "Casual": 3,
    "Minimalist": 2,
    "Vintage": 1
}


PATTERN_DISTRIBUTION = {
    "Solid": 16,
    "Floral": 6,
    "Striped": 4,
    "Plaid": 2,
    "Polka Dot": 1,
    "Abstract": 1
}


BRAND_DISTRIBUTION = {
    "Demo Brand A": 9,
    "Demo Brand B": 7,
    "Demo Brand C": 5,
    "Demo Brand D": 4,
    "Demo Brand E": 3,
    "Demo Brand F": 2
}


PRICE_RANGES = {
    "Dress": (80, 500),
    "Skirt": (40, 250),
    "T-shirt": (15, 100),
    "Shirt": (40, 220),
    "Pants": (50, 300),
    "Jacket": (100, 600)
}


MATERIAL_OPTIONS = {
    "Dress": [
        "100% Cotton",
        "100% Silk",
        "100% Polyester",
        "70% Viscose, 30% Linen"
    ],
    "Skirt": [
        "100% Cotton",
        "100% Polyester",
        "80% Wool, 20% Nylon"
    ],
    "T-shirt": [
        "100% Cotton",
        "95% Cotton, 5% Elastane"
    ],
    "Shirt": [
        "100% Cotton",
        "100% Silk",
        "100% Linen"
    ],
    "Pants": [
        "100% Cotton",
        "98% Cotton, 2% Elastane",
        "100% Wool"
    ],
    "Jacket": [
        "100% Wool",
        "100% Cotton",
        "80% Wool, 20% Polyester"
    ]
}


def create_distribution(distribution, seed):

    values = []

    for label, count in distribution.items():

        values.extend([label] * count)

    rng = random.Random(seed)

    rng.shuffle(values)

    return values


def load_catalog_records():

    if not GROUND_TRUTH.exists():
        return []

    with GROUND_TRUTH.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    rows.sort(key=lambda row: row["sample_id"])

    styles = create_distribution(
        STYLE_DISTRIBUTION, SEED
    )

    patterns = create_distribution(
        PATTERN_DISTRIBUTION, SEED + 1
    )

    brands = create_distribution(
        BRAND_DISTRIBUTION, SEED + 2
    )

    records = []

    for i, row in enumerate(rows):

        image_path = CATALOG_DIR / row["image_path"]


        sample_id = row["sample_id"]

        rng = random.Random(
            f"{SEED}:{sample_id}"
        )

        category = row.get("category", "")

        price_min, price_max = PRICE_RANGES.get(
            category, (30, 200)
        )

        price = round(
            rng.triangular(
                price_min,
                price_max,
                price_min + (price_max-price_min)*0.25
            ),
            2
        )

        # Synthetic purchasing seasonality
        month = rng.choices(
            range(1, 13),
            weights=[
                1, 1, 2, 3, 3, 2,
                1, 1, 3, 4, 6, 3
            ],
            k=1
        )[0]

        day = rng.randint(
            1, 15 if month == 12 else 28
        )

        purchase_date = date(
            2026, month, day
        ).isoformat()

        material = rng.choice(
            MATERIAL_OPTIONS.get(
                category,
                ["100% Cotton"]
            )
        )

        profile = {
            "name": (
                row.get("product_name")
                or sample_id
            ),
            "category": category,
            "color": row.get("color", ""),
            "style": (
                row.get("style")
                or styles[i % len(styles)]
            ),
            "pattern": (
                row.get("pattern")
                or patterns[i % len(patterns)]
            ),
            "brand": (
                row.get("brand")
                or brands[i % len(brands)]
            ),
            "size": rng.choice(
                ["XS", "S", "S", "M", "M", "L"]
            ),
            "material": material,
            "country_of_origin": "",
            "care_instructions": "",
            "price": price,
            "purchase_date": purchase_date,
            "seller": "Demo Retailer",
            "notes": (
                "Demonstration record. Missing attributes "
                "and purchase information are synthetic "
                "and may not match the actual product."
            ),
            "data_source": "catalog_demo",
            "synthetic_fields": [
                field
                for field in ("style", "pattern", "brand")
                if not row.get(field)
            ] + [
                "size",
                "material",
                "price",
                "purchase_date",
                "seller"
            ]
        }

        records.append({
            "garment_id": sample_id,
            "profile": profile,
            "image": catalog_image(image_path, row)
        })

    return records
