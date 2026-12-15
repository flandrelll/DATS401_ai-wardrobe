import torch
import open_clip
from PIL import Image

MODEL_ID = "hf-hub:Marqo/marqo-fashionSigLIP"

ATTRIBUTES = {
    "category": [
        "T-shirt", "Shirt", "Blouse", "Sweater",
        "Cardigan", "Blazer", "Jacket", "Coat",
        "Dress", "Skirt", "Jeans", "Trousers",
        "Shorts", "Vest", "Hoodie"
    ],
    "color": [
        "Black", "White", "Ivory", "Gray",
        "Beige", "Brown", "Red", "Pink",
        "Orange", "Yellow", "Green", "Blue",
        "Purple", "Multicolor"
    ],
    "style": [
        "Casual", "Classic", "Elegant", "Minimalist",
        "Business", "Sporty", "Vintage",
        "Romantic", "Streetwear", "Formal"
    ],
    "pattern": [
        "Solid", "Striped", "Plaid", "Floral",
        "Polka dot", "Geometric", "Animal print",
        "Graphic print"
    ]
}


class FashionModel:

    def __init__(self):

        self.device = "cpu"

        torch.set_num_threads(2)

        print("Loading FashionSigLIP...", flush=True)

        self.model, _, self.preprocess = (
            open_clip.create_model_and_transforms(
                MODEL_ID
            )
        )

        self.tokenizer = open_clip.get_tokenizer(
            MODEL_ID
        )

        self.model = self.model.to(self.device)
        self.model.eval()

        self.text_embeddings = {}

        with torch.inference_mode():

            for attribute, labels in ATTRIBUTES.items():

                if attribute == "category":
                    prompts = [
                        f"a photo of a {label.lower()}"
                        for label in labels
                    ]
                else:
                    prompts = [
                        f"{label.lower()} clothing"
                        for label in labels
                    ]

                tokens = self.tokenizer(prompts).to(
                    self.device
                )

                self.text_embeddings[attribute] = (
                    self.model.encode_text(
                        tokens,
                        normalize=True
                    )
                )

        print("FashionSigLIP loaded successfully!", flush=True)

    def predict(self, image: Image.Image):

        image = image.convert("RGB")

        image_input = self.preprocess(image)
        image_input = image_input.unsqueeze(0).to(
            self.device
        )

        predictions = {}

        with torch.inference_mode():

            image_features = self.model.encode_image(
                image_input,
                normalize=True
            )

            for attribute, labels in ATTRIBUTES.items():

                similarities = (
                    image_features
                    @ self.text_embeddings[attribute].T
                )[0]

                scores = (
                    100.0 * similarities
                ).softmax(dim=-1)

                ranked = scores.argsort(
                    descending=True
                ).tolist()

                predictions[attribute] = [
                    {
                        "label": labels[i],
                        "similarity": float(similarities[i]),
                        "relative_score": float(scores[i])
                    }
                    for i in ranked
                ]

        return {
            "model": MODEL_ID,
            "predictions": predictions,
            "score_type": "relative_matching_score",
            "calibrated": False,
            "requires_review": True,
            "embedding": image_features[0].tolist()
        }
