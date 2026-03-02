from __future__ import annotations

import logging

import numpy as np
import torch
from transformers import CLIPModel, CLIPProcessor

logger = logging.getLogger(__name__)


# Global cache for loaded models
_MODEL_CACHE: dict[tuple[str, str], tuple[CLIPModel, CLIPProcessor]] = {}


class CLIPEmbedder:
    """CLIP-based text embedder for LatentViabilityFilter (LVF)."""

    def __init__(
        self,
        model_name: str = "openai/clip-vit-base-patch32",
        device: str | None = None,
    ) -> None:
        """Initialize CLIP embedder.

        Args:
            model_name: HuggingFace model hub name
            device: 'cpu' or 'cuda'. If None, auto-detect.
        """
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        cache_key = (model_name, self.device)
        if cache_key in _MODEL_CACHE:
            logger.info("Using cached CLIP model %s on %s", model_name, self.device)
            self.model, self.processor = _MODEL_CACHE[cache_key]
            return

        logger.info("Loading CLIP model %s on %s...", model_name, self.device)
        try:
            model = CLIPModel.from_pretrained(model_name).to(self.device)
            processor = CLIPProcessor.from_pretrained(model_name)
            model.eval()

            self.model = model
            self.processor = processor
            _MODEL_CACHE[cache_key] = (model, processor)
        except Exception:
            logger.exception("Failed to load CLIP model")
            raise

    def embed(self, prompt: str) -> np.ndarray:
        """Get normalized embedding for a single prompt."""
        # Handle empty string by replacing with space to avoid errors.
        # CLIP processor usually handles empty string OK.
        text = prompt if prompt else " "

        inputs = self.processor(text=[text], return_tensors="pt", padding=True, truncation=True)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            text_features = self.model.get_text_features(**inputs)

        # Normalize
        text_features = text_features / text_features.norm(p=2, dim=-1, keepdim=True)
        return text_features.cpu().numpy()[0]

    def embed_batch(self, prompts: list[str]) -> np.ndarray:
        """Get normalized embeddings for a list of prompts."""
        if not prompts:
            return np.array([])

        # Handle empty strings
        texts = [p if p else " " for p in prompts]

        inputs = self.processor(text=texts, return_tensors="pt", padding=True, truncation=True)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            text_features = self.model.get_text_features(**inputs)

        text_features = text_features / text_features.norm(p=2, dim=-1, keepdim=True)
        return text_features.cpu().numpy()
