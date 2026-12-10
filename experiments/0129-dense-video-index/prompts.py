"""The words the stored embeddings are read against.

An embedding says nothing until it is compared with text. Each `Question` is
a set of named groups of phrases; a picture's answer is the share of softmax
mass each group takes. The phrases were written before any label was scored
and are embedded once, on the CPU, into `prompts.npz`.

    data/venvs/video-index/bin/python experiments/0129-dense-video-index/prompts.py
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from corpus import OUT_DIR

BANK = OUT_DIR / "prompts.npz"
TEMPERATURE = 100.0


@dataclass(frozen=True)
class Question:
    name: str
    model: str
    template: str
    groups: dict[str, tuple[str, ...]]

    @property
    def phrases(self) -> list[str]:
        return [self.template.format(phrase) for group in self.groups.values() for phrase in group]

    @property
    def group_of(self) -> np.ndarray:
        return np.array([number for number, group in enumerate(self.groups.values()) for _ in group])


WHICH_ANIMAL = Question("animal", "taxonomic", "a photo of {}.", {
    "corvid": ("American Crow", "Common Raven", "Fish Crow", "Carrion Crow", "Hooded Crow", "Rook",
               "Western Jackdaw", "Eurasian Magpie", "Black-billed Magpie", "House Crow", "Large-billed Crow",
               "Australian Raven", "Pied Crow", "Blue Jay", "Steller's Jay"),
    "owl": ("Great Horned Owl", "Barred Owl", "Barn Owl", "Snowy Owl", "Eastern Screech-Owl", "Tawny Owl",
            "Eurasian Eagle-Owl", "Long-eared Owl"),
    "hawk": ("Red-tailed Hawk", "Cooper's Hawk", "Red-shouldered Hawk", "Sharp-shinned Hawk", "Common Buzzard",
             "Northern Goshawk", "Eurasian Sparrowhawk", "Red Kite", "Northern Harrier"),
    "eagle": ("Bald Eagle", "Golden Eagle", "White-tailed Eagle", "Osprey"),
    "falcon": ("Peregrine Falcon", "American Kestrel", "Merlin", "Common Kestrel"),
    "other bird": ("Rock Pigeon", "Herring Gull", "Ring-billed Gull", "European Starling", "Common Grackle",
                   "American Robin", "House Sparrow", "Mallard", "Canada Goose", "Turkey Vulture",
                   "Great Blue Heron", "Mourning Dove", "Red-winged Blackbird"),
    "mammal": ("Eastern Gray Squirrel", "Domestic Cat", "Domestic Dog", "Raccoon", "Red Fox", "Human"),
})

FLYING = Question("flying", "general", "a photo of {}.", {
    "flying": ("a bird flying with its wings spread", "a bird in flight", "a crow flying through the air"),
    "perched": ("a bird perched on a branch", "a bird standing on the ground", "a bird sitting on a roof",
                "a crow perched on a wire", "a bird standing on a railing"),
})

FOOD = Question("food", "general", "a photo of {}.", {
    "food": ("a bird eating food", "crows eating peanuts", "a bird at a bird feeder",
             "a hand offering food to a bird", "a bird with food in its beak", "birds eating from a dish"),
    "no food": ("a bird perched in a tree", "a bird on a rooftop", "birds flying in the sky", "a bird on a wire",
                "a bird standing on a lawn", "a street with trees", "a bird calling from a branch"),
})

SKY = Question("sky", "general", "a photo of {}.", {
    "sky": ("a bird against the open sky", "a bird silhouetted against a grey sky", "a bird on a treetop against the sky"),
    "ground": ("a bird in front of leaves and branches", "a bird on the ground", "a bird in front of a building",
               "a bird on grass", "a bird on pavement"),
})

QUESTIONS = (WHICH_ANIMAL, FLYING, FOOD, SKY)


class PromptBank:
    """Text embeddings for every question, and the reading of a picture."""

    def __init__(self):
        with np.load(BANK) as stored:
            self.text = {question.name: stored[question.name] for question in QUESTIONS}

    def answer(self, question: Question, pictures: np.ndarray) -> np.ndarray:
        """Rows are pictures, columns the question's groups, summing to one."""
        logits = TEMPERATURE * pictures @ self.text[question.name].T
        mass = np.exp(logits - logits.max(axis=1, keepdims=True))
        mass /= mass.sum(axis=1, keepdims=True)
        groups = question.group_of
        return np.stack([mass[:, groups == g].sum(axis=1) for g in range(len(question.groups))], axis=1)


class TextEncoders:
    def __init__(self):
        import open_clip
        from transformers import CLIPModel, CLIPTokenizer

        from index import Embedders

        self.clip = CLIPModel.from_pretrained(Embedders.CLIP).eval()
        self.clip_tokens = CLIPTokenizer.from_pretrained(Embedders.CLIP)
        self.bioclip = open_clip.create_model_and_transforms(Embedders.BIOCLIP)[0].eval()
        self.bioclip_tokens = open_clip.get_tokenizer(Embedders.BIOCLIP)

    def embed(self, question: Question) -> np.ndarray:
        import torch

        with torch.no_grad():
            if question.model == "taxonomic":
                features = self.bioclip.encode_text(self.bioclip_tokens(question.phrases))
            else:
                tokens = self.clip_tokens(question.phrases, padding=True, return_tensors="pt")
                features = self.clip.get_text_features(**tokens)
                features = getattr(features, "pooler_output", features)
        return (features / features.norm(dim=-1, keepdim=True)).numpy().astype(np.float32)


if __name__ == "__main__":
    encoders = TextEncoders()
    np.savez(BANK, **{question.name: encoders.embed(question) for question in QUESTIONS})
    print(f"{sum(len(q.phrases) for q in QUESTIONS)} phrases -> {BANK}")
