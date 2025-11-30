"""
Simple embedder wrapper using sentence-transformers.

Run-time notes:
- The model downloads the first time you run it. Be patient.
"""
from sentence_transformers import SentenceTransformer
import numpy as np


class Embedder:
    """Wraps a SentenceTransformer model and returns numpy vectors.

    Usage:
        e = Embedder()
        vecs = e.embed(["hello world", "another sentence"])
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = SentenceTransformer(self.model_name)

    def embed(self, texts):
        """Embed a list of texts and return a 2D numpy array (n x dim).

        Args:
            texts (List[str])
        Returns:
            np.ndarray
        """
        if isinstance(texts, str):
            texts = [texts]
        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return np.array(embeddings)
