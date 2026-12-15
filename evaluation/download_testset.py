import csv
import random
from collections import Counter
from pathlib import Path
from io import BytesIO

import requests
from PIL import Image


# Configuration
SEED = 401
SAMPLES_PER_CATEGORY = 5

DATASET = (
    "benitomartin/"
    "fashion-product-images-small-384x512"
)

SOURCE_URL = f"https://huggingface.co/datasets/{DATASET}"

API_URL = "https://datasets-server.huggingface.co/filter"

ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = ROOT / "data" / "evaluation" / "catalog_test"

IMAGE_DIR = OUTPUT_DIR / "images"

IMAGE_DIR.mkdir(parents=True, exist_ok=True)

CATEGORY_MAP = {
    "Dresses": "Dress",
    "Skirts": "Skirt",
    "Tshirts": "T-shirt",
    "Shirts": "Shirt",
    "Trousers": "Pants",
    "Jackets": "Jacket"
}

COLOR_MAP = {
    "Grey": "Gray",
    "Navy Blue": "Navy",
    "Off White": "Off White",
    "Multi": "Multicolor"
}

rng = random.Random(SEED)

session = requests.Session()


def fetch_candidates(article_type):

    params = {
        "dataset": DATASET,
        "config": "default",
        "split": "train",
        "where": (
            f'"articleType" = \'{article_type}\' '
            'AND "masterCategory" = \'Apparel\' '
            'AND "gender" = \'Women\''
        ),
        "offset": 0,
        "length": 100
    }

    response = session.get(
        API_URL,
        params=params,
        timeout=120
    )

    response.raise_for_status()

    rows = response.json()["rows"]

    return rows


def select_candidates(rows):

    candidates = sorted(
        rows,
        key=lambda item: item["row"]["id"]
    )

    rng.shuffle(candidates)

    selected = []
    used_ids = set()
    used_colors = set()
    used_names = set()

    # Prefer different colors and product names
    for item in candidates:

        row = item["row"]

        source_id = row["id"]
        color = row.get("baseColour") or ""
        name = row.get("productDisplayName") or ""

        if source_id in used_ids:
            continue

        if name in used_names:
            continue

        if not color or color in used_colors:
            continue

        selected.append(item)

        used_ids.add(source_id)
        used_colors.add(color)
        used_names.add(name)

    # Remaining distinct products as backups
    for item in candidates:

        row = item["row"]

        if row["id"] in used_ids:
            continue

        name = row.get("productDisplayName") or ""

        if name in used_names:
            continue

        selected.append(item)

        used_ids.add(row["id"])
        used_names.add(name)

    return selected


def save_image(image_url, destination):

    response = session.get(
        image_url,
        timeout=60
    )

    response.raise_for_status()

    with Image.open(BytesIO(response.content)) as image:

        image = image.convert("RGB")

        image.save(
            destination,
            format="JPEG",
            quality=95
        )

    return destination.exists()


def main():

    records = []
    seen_source_ids = set()

    for source_category, category in CATEGORY_MAP.items():

        print(f"\nCollecting {category}...")

        candidates = fetch_candidates(source_category)

        candidates = select_candidates(candidates)

        count = 0

        for item in candidates:

            row = item["row"]

            source_id = row["id"]

            if source_id in seen_source_ids:
                continue

            image_info = row.get("image")

            if not isinstance(image_info, dict):
                continue

            image_url = image_info.get("src")

            if not image_url:
                continue

            sample_id = f"G{len(records) + 1:03d}"

            filename = f"{sample_id}_{source_id}.jpg"

            destination = IMAGE_DIR / filename

            try:

                save_image(image_url, destination)

            except (requests.RequestException, OSError) as exc:

                print(f"Skipped {source_id}: {exc}")
                continue

            source_color = row.get("baseColour") or ""

            color = COLOR_MAP.get(
                source_color,
                source_color
            )

            records.append({
                "sample_id": sample_id,
                "image_path": f"images/{filename}",
                "source_dataset": DATASET,
                "source_id": source_id,
                "source_row_index": item["row_idx"],
                "source_url": SOURCE_URL,
                "product_name": row.get(
                    "productDisplayName", ""
                ),
                "gender": row.get("gender", ""),
                "source_category": source_category,
                "category": category,
                "source_color": source_color,
                "color": color,
                "usage": row.get("usage", ""),
                "style": "",
                "pattern": "",
                "annotation_status": "source_labeled",
                "split": "test",
                "image_source": "online_catalog",
                "sampling_seed": SEED
            })

            seen_source_ids.add(source_id)

            count += 1

            print(
                f"  {sample_id}: "
                f"{category} | {color} | "
                f"{row.get('productDisplayName', '')}"
            )

            if count == SAMPLES_PER_CATEGORY:
                break

        if count < SAMPLES_PER_CATEGORY:

            raise RuntimeError(
                f"Only collected {count} images for "
                f"{category}; expected "
                f"{SAMPLES_PER_CATEGORY}."
            )

    assert len(records) == 30

    csv_path = OUTPUT_DIR / "ground_truth.csv"

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(records[0])
        )

        writer.writeheader()
        writer.writerows(records)

    print("\n" + "=" * 50)
    print("DATASET COLLECTION COMPLETE")
    print("=" * 50)

    print(f"Total images: {len(records)}")

    print("\nCategory distribution:")

    for category, count in Counter(
        row["category"] for row in records
    ).items():

        print(f"  {category}: {count}")

    print("\nColor distribution:")

    for color, count in Counter(
        row["color"] for row in records
    ).most_common():

        print(f"  {color}: {count}")

    print(f"\nGround truth: {csv_path}")
    print(f"Image folder: {IMAGE_DIR}")


if __name__ == "__main__":
    main()
