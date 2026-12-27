"""Turn text into a vector: 384 numbers that describe its meaning."""

from functools import lru_cache

from fastembed import TextEmbedding

MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def load_model():
    return TextEmbedding(MODEL)


def embed_many(texts):
    return [str(vector.tolist()) for vector in load_model().embed(texts, batch_size=16)]


@lru_cache(maxsize=5000)
def embed(text):
    return embed_many([text])[0]