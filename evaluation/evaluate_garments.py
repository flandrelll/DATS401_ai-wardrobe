import csv
import sys
import json
import time
import hashlib

from pathlib import Path
from collections import Counter

import requests


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "client"))

from utils.api_client import predict_garment


DATA_DIR = ROOT / "data/evaluation/catalog_test"

GROUND_TRUTH = DATA_DIR / "ground_truth.csv"

RESULT_DIR = ROOT / "evaluation/results"

RESULT_DIR.mkdir(parents=True, exist_ok=True)

RESULT_FILE = RESULT_DIR / "garment_predictions.csv"

ATTRIBUTES = [
    "category",
    "color",
    "style",
    "pattern"
]

FIELDS = [
    "sample_id",
    "image_path",
    "image_sha256",
    "product_name",
    "ground_truth_category",
    "ground_truth_color",
    "predicted_category",
    "predicted_color",
    "predicted_style",
    "predicted_pattern",
    "category_candidates",
    "color_candidates",
    "style_candidates",
    "pattern_candidates",
    "latency_seconds",
    "status",
    "error"
]


def load_ground_truth():

    if not GROUND_TRUTH.exists():

        raise FileNotFoundError(
            "Ground truth missing. "
            "Run evaluation/download_testset.py first."
        )

    with GROUND_TRUTH.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    if len(rows) != 30:

        raise ValueError(
            f"Expected 30 samples, found {len(rows)}."
        )

    ids = [row["sample_id"] for row in rows]

    if len(set(ids)) != len(ids):

        raise ValueError("Duplicate sample IDs.")

    if not all(
        row.get("category") and row.get("color")
        for row in rows
    ):

        raise ValueError(
            "Missing category or color annotations."
        )

    for row in rows:

        path = DATA_DIR / row["image_path"]

        if not path.is_file():

            raise FileNotFoundError(path)

    return rows


def load_existing_results():

    if not RESULT_FILE.exists():
        return {}

    with RESULT_FILE.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return {
            row["sample_id"]: row
            for row in csv.DictReader(file)
        }


def save_results(results):

    temporary = RESULT_FILE.with_suffix(".tmp")

    with temporary.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS
        )

        writer.writeheader()

        for sample_id in sorted(results):

            writer.writerow(results[sample_id])

    temporary.replace(RESULT_FILE)


def predict_with_retry(image_bytes, filename):

    for attempt in range(3):

        try:

            start = time.perf_counter()

            result = predict_garment(
                image_bytes,
                filename,
                "image/jpeg"
            )

            latency = time.perf_counter() - start

            return result, latency

        except requests.HTTPError as exc:

            status = exc.response.status_code

            retryable = (
                status == 429
                or status >= 500
            )

            if not retryable or attempt == 2:
                raise

            time.sleep(5 * (attempt + 1))

        except (
            requests.Timeout,
            requests.ConnectionError
        ):

            if attempt == 2:
                raise

            time.sleep(5 * (attempt + 1))


def evaluate_sample(row):

    path = DATA_DIR / row["image_path"]

    image_bytes = path.read_bytes()

    image_hash = hashlib.sha256(
        image_bytes
    ).hexdigest()

    output = {
        field: ""
        for field in FIELDS
    }

    output.update({
        "sample_id": row["sample_id"],
        "image_path": row["image_path"],
        "image_sha256": image_hash,
        "product_name": row.get("product_name", ""),
        "ground_truth_category": row["category"],
        "ground_truth_color": row["color"],
        "status": "pending"
    })

    try:

        result, latency = predict_with_retry(
            image_bytes,
            path.name
        )

        predictions = result["predictions"]

        for attribute in ATTRIBUTES:

            candidates = predictions.get(
                attribute, []
            )

            output[f"predicted_{attribute}"] = (
                candidates[0]["label"]
                if candidates else ""
            )

            output[f"{attribute}_candidates"] = (
                json.dumps(
                    candidates,
                    ensure_ascii=False
                )
            )

        if not all(
            output[f"predicted_{attribute}"]
            for attribute in ("category", "color")
        ):

            raise ValueError(
                "Missing category or color prediction."
            )

        output["latency_seconds"] = round(
            latency, 4
        )

        output["status"] = "success"

    except requests.HTTPError as exc:

        output["status"] = "error"

        output["error"] = (
            f"HTTP {exc.response.status_code}"
        )

        if exc.response.status_code in (401, 403):

            print("Authentication failed.")
            print("Check local server configuration.")
            raise

    except requests.RequestException as exc:

        output["status"] = "error"
        output["error"] = type(exc).__name__

    except (
        ValueError,
        OSError,
        KeyError,
        TypeError
    ) as exc:

        output["status"] = "error"
        output["error"] = str(exc)

    return output


def main():

    rows = load_ground_truth()

    existing = load_existing_results()

    results = {}

    print("=" * 60)
    print("AI WARDROBE - BATCH EVALUATION")
    print("=" * 60)
    print(f"Samples: {len(rows)}")

    for index, row in enumerate(rows, start=1):

        sample_id = row["sample_id"]

        previous = existing.get(sample_id)

        path = DATA_DIR / row["image_path"]

        current_hash = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        if (
            previous
            and previous["status"] == "success"
            and previous.get("image_sha256") == current_hash
            and previous["ground_truth_category"] == row["category"]
            and previous["ground_truth_color"] == row["color"]
        ):

            results[sample_id] = previous

            print(
                f"[{index:02d}/{len(rows)}] "
                f"{sample_id}: already evaluated"
            )

        else:

            output = evaluate_sample(row)

            results[sample_id] = output

            print(
                f"[{index:02d}/{len(rows)}] "
                f"{sample_id} | "
                f"True: {row['category']} / {row['color']} | "
                f"Pred: {output['predicted_category']} / "
                f"{output['predicted_color']} | "
                f"{output['latency_seconds']}s | "
                f"{output['status']}",
                flush=True
            )

            if output["error"]:
                print("  Error:", output["error"])

        # Keep previously completed rows on disk.
        existing.update(results)

        save_results({
            sample["sample_id"]: existing[sample["sample_id"]]
            for sample in rows
            if sample["sample_id"] in existing
        })

    successful = [
        row for row in results.values()
        if row["status"] == "success"
    ]

    print("\n" + "=" * 60)
    print("EVALUATION COMPLETE")
    print("=" * 60)

    print("Total samples:", len(rows))
    print("Successful:", len(successful))
    print("Failed:", len(rows) - len(successful))

    for attribute in ("category", "color"):

        print(f"\nGROUND TRUTH {attribute.upper()}")

        for label, count in Counter(
            row[f"ground_truth_{attribute}"]
            for row in successful
        ).most_common():

            print(f"  {label}: {count}")

        print(f"\nPREDICTED {attribute.upper()}")

        for label, count in Counter(
            row[f"predicted_{attribute}"]
            for row in successful
        ).most_common():

            print(f"  {label}: {count}")

    if successful:

        latencies = [
            float(row["latency_seconds"])
            for row in successful
        ]

        print(
            f"\nMean request latency: "
            f"{sum(latencies)/len(latencies):.2f}s"
        )

    print("\nResults saved to:", RESULT_FILE)


if __name__ == "__main__":
    main()
