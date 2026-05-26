import os
import math
import httpx

HF_API_URL = os.getenv(
    "HF_API_URL",
    "https://router.huggingface.co/hf-inference/models/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/pipeline/feature-extraction"
)
HF_TOKEN = os.getenv("HF_TOKEN")


def _headers():
    return {
        "Authorization": f"Bearer {HF_TOKEN}",
        "Content-Type": "application/json",
    }


def _mean_pooling(output):
    if not output:
        return []
    if isinstance(output[0], (int, float)):
        return output
    dimension = len(output[0])
    pooled = [0.0] * dimension
    for token_vector in output:
        for i, value in enumerate(token_vector):
            pooled[i] += float(value)
    count = len(output)
    return [value / count for value in pooled]


def get_embedding(text: str) -> list[float]:
    payload = {"inputs": text.strip()}
    with httpx.Client(timeout=60.0) as client:
        response = client.post(HF_API_URL, headers=_headers(), json=payload)
    data = response.json()
    return _mean_pooling(data)


def cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    if not vec1 or not vec2 or len(vec1) != len(vec2):
        return 0.0
    dot = sum(a * b for a, b in zip(vec1, vec2))
    norm1 = math.sqrt(sum(a * a for a in vec1))
    norm2 = math.sqrt(sum(b * b for b in vec2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)