"""Módulo de análise semântica e TF-IDF para ranqueamento de currículos."""

import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer, util

MODEL_NAME = "paraphrase-multilingual-mpnet-base-v2"
_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    """Carrega o modelo SentenceTransformer sob demanda."""
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def clean_text(text: str) -> str:
    """Remove símbolos, espaços extras e deixa tudo minúsculo."""
    text = re.sub(r"\s+", " ", text or "")
    text = re.sub(r"[^a-zA-ZÀ-ÿ0-9 ]", "", text)
    return text.lower().strip()


def semantic_similarity(job_desc: str, candidates: list[dict]) -> np.ndarray:
    """Calcula similaridade semântica via embeddings."""
    if not candidates or not job_desc:
        return np.zeros(len(candidates), dtype=float)
    model = _get_model()
    job_emb = model.encode(job_desc, convert_to_tensor=True)
    cand_embs = model.encode([c["text"] for c in candidates], convert_to_tensor=True)
    sims = util.pytorch_cos_sim(job_emb, cand_embs)[0].cpu().numpy()
    return sims


def tfidf_similarity(job_desc: str, candidates: list[dict]) -> np.ndarray:
    """Calcula similaridade lexical via TF-IDF."""
    if not candidates or not job_desc:
        return np.zeros(len(candidates), dtype=float)
    texts = [job_desc] + [c["text"] for c in candidates]
    if not any(t.strip() for t in texts):
        return np.zeros(len(candidates), dtype=float)
    vectorizer = TfidfVectorizer(stop_words=None)
    try:
        tfidf = vectorizer.fit_transform(texts)
    except ValueError:
        return np.zeros(len(candidates), dtype=float)
    job_vec = tfidf[0:1]
    cand_vecs = tfidf[1:]
    return (cand_vecs @ job_vec.T).toarray().flatten()


def analyze_candidates(job_description: str, candidates: list[dict]) -> list[dict]:
    """Combina análise semântica (75%) + TF-IDF (25%) sem mutar a entrada."""
    if not candidates:
        return []

    cleaned_job = clean_text(job_description)
    cleaned_candidates = [
        {**c, "text": clean_text(c.get("text", ""))}
        for c in candidates
    ]

    sem_sim = semantic_similarity(cleaned_job, cleaned_candidates)
    tfidf_sim = tfidf_similarity(cleaned_job, cleaned_candidates)

    combined = 0.75 * sem_sim + 0.25 * tfidf_sim
    scored = []
    for i, c in enumerate(cleaned_candidates):
        scored.append({**c, "score": float(np.clip(combined[i], 0, 1))})

    return sorted(scored, key=lambda x: x["score"], reverse=True)
