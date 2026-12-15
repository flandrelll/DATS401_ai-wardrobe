import numpy as np
from paddleocr import PaddleOCR


class OCRModel:

    def __init__(self):

        print("Loading PaddleOCR...", flush=True)

        self.model = PaddleOCR(
            text_detection_model_name="PP-OCRv5_mobile_det",
            text_recognition_model_name="PP-OCRv5_mobile_rec",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            enable_mkldnn=False,
            cpu_threads=2,
            device="cpu"
        )

        print("PaddleOCR loaded successfully!", flush=True)

    def predict(self, image):

        image = image.convert("RGB")
        image_array = np.array(image)[:, :, ::-1].copy()

        results = self.model.predict(image_array)

        lines = []

        for result in results:

            data = result.json["res"]

            for text, score, polygon in zip(
                data["rec_texts"],
                data["rec_scores"],
                data["rec_polys"]
            ):

                if not text.strip():
                    continue

                lines.append({
                    "text": text,
                    "recognition_score": float(score),
                    "polygon": np.asarray(polygon).tolist()
                })

        raw_text = "\n".join(
            line["text"] for line in lines
        )

        mean_score = (
            sum(line["recognition_score"] for line in lines)
            / len(lines)
            if lines else None
        )

        return {
            "model": "PP-OCRv5-mobile",
            "raw_text": raw_text,
            "lines": lines,
            "line_count": len(lines),
            "mean_recognition_score": mean_score,
            "score_type": "ocr_recognition_score",
            "calibrated": False,
            "requires_review": True
        }