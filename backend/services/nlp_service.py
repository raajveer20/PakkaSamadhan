import re
from typing import List, Tuple, Dict, Any, Optional
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import normalize

from app.config import settings

_st_model = None
_st_load_failed = False


def _get_sentence_transformer():
    global _st_model, _st_load_failed
    if _st_load_failed:
        return None
    if _st_model is not None:
        return _st_model
    try:
        from sentence_transformers import SentenceTransformer

        _st_model = SentenceTransformer(settings.EMBEDDING_MODEL)
        return _st_model
    except Exception:
        _st_load_failed = True
        return None


class FallbackVectorizer:
    """Deterministic TF-IDF + SVD embedding fallback if SentenceTransformer cannot load."""

    _HINGLISH_MAP = {
        "paani": "water",
        "nalkon": "tap",
        "tanki": "tank",
        "subah": "morning",
        "boond": "drop",
        "kachra": "garbage",
        "gadi": "van",
        "safai": "sanitation",
        "badboo": "smell",
        "barish": "rain",
        "andhera": "dark",
        "raat": "night",
        "naali": "drain",
        "naala": "drain",
        "ganda": "dirty",
        "gaddhe": "pothole",
        "gaddhon": "pothole",
        "sadak": "road",
        "bharai": "patchwork",
        "bijli": "electricity",
        "shaam": "evening",
        "buddha": "old age",
        "ruka": "pending",
        "kagaz": "document",
    }

    def __init__(self):
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

        custom_stops = list(ENGLISH_STOP_WORDS) + [
            "ward", "chowk", "nagar", "colony", "market", "town", "station",
            "gandhi", "nehru", "subhash", "ambedkar", "shastri", "azad", "model",
            "kisan", "mandi", "hospital", "crossing", "temple", "old", "bus", "stand",
            "lane", "block", "sector", "near", "mein", "hai", "hain", "ki", "ka", "ke",
            "ko", "se", "par", "nahi", "rahi", "raha", "ho", "gaya", "gayi", "kar",
        ]
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=1500,
            min_df=2,
            max_df=0.45,
            stop_words=custom_stops,
            sublinear_tf=True,
        )
        self.svd: Optional[TruncatedSVD] = None
        self.fitted = False

    def _normalize_text(self, text: str) -> str:
        tokens = text.lower().split()
        mapped = [self._HINGLISH_MAP.get(re.sub(r"[^a-z]", "", t), t) for t in tokens]
        return " ".join(mapped)

    def fit_transform(self, texts: List[str]) -> np.ndarray:
        norm_texts = [self._normalize_text(t) for t in texts]
        mat = self.vectorizer.fit_transform(norm_texts)
        self.fitted = True
        return normalize(mat.toarray(), norm="l2").astype(np.float32)

    def transform(self, texts: List[str]) -> np.ndarray:
        if not self.fitted:
            return np.zeros((len(texts), 16), dtype=np.float32)
        norm_texts = [self._normalize_text(t) for t in texts]
        mat = self.vectorizer.transform(norm_texts)
        return normalize(mat.toarray(), norm="l2").astype(np.float32)


_fallback_embedder = FallbackVectorizer()


def embed_texts(texts: List[str]) -> Tuple[np.ndarray, str]:
    model = _get_sentence_transformer()
    if model is not None:
        emb = model.encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(emb, dtype=np.float32), settings.EMBEDDING_MODEL

    emb = _fallback_embedder.fit_transform(texts)
    return emb, "tfidf-svd-fallback"


def embed_query(text: str, mode: str) -> np.ndarray:
    if mode != "tfidf-svd-fallback":
        model = _get_sentence_transformer()
        if model is not None:
            emb = model.encode([text], normalize_embeddings=True, show_progress_bar=False)
            return np.asarray(emb[0], dtype=np.float32)
    return _fallback_embedder.transform([text])[0]


def _choose_k(embeddings: np.ndarray) -> int:
    n = len(embeddings)
    if n < 10:
        return max(1, min(2, n))
    if n < 60:
        return min(5, max(2, n // 10))

    candidates = [k for k in range(7, 10) if k < n]
    if not candidates:
        return min(6, n)

    # Sample up to 600 points for fast silhouette evaluation
    sample_idx = np.linspace(0, n - 1, min(600, n), dtype=int)
    sample_emb = embeddings[sample_idx]

    best_k = 8
    best_score = -1.0
    for k in candidates:
        km = KMeans(n_clusters=k, n_init=8, random_state=42)
        labels = km.fit_predict(sample_emb)
        if len(set(labels)) < 2:
            continue
        score = silhouette_score(sample_emb, labels, metric="cosine")
        if score > best_score:
            best_score = score
            best_k = k
    return best_k


def _generate_cluster_label(texts: List[str], categories: List[str]) -> str:
    combined = " ".join(texts).lower()
    dominant_cat = pd.Series(categories).mode().iloc[0] if categories else "General"

    # Extract top distinctive domain keywords using word boundaries
    keyword_rules = [
        (["pressure", "paani", "water", "pump", "pipeline", "nalkon", "booster"], "Water Pressure & Pump"),
        (["garbage", "kachra", "waste", "pickup", "dustbin", "sanitation", "safai", "tipper"], "Missed Garbage Pickup"),
        (["streetlight", "streetlights", "lights", "barish", "drizzle", "luminaire"], "Post-Rain Streetlights"),
        (["pension", "verification", "aadhaar", "kyc", "widow", "disbursement", "buddha"], "Pension Verification Delay"),
        (["sewer", "sewage", "drain", "drainage", "naali", "naala", "manhole", "desilted"], "Sewer & Drain Overflow"),
        (["pothole", "potholes", "gaddhe", "gaddhon", "sadak", "patchwork", "footpath", "asphalt"], "Road Potholes & Patchwork"),
        (["voltage", "transformer", "bijli", "fluctuation", "tripping", "feeder"], "Voltage & Transformer Trips"),
        (["swings", "encroachment", "stray", "loudspeaker", "vendor", "ambulance"], "Civic Parks & Encroachment"),
    ]
    best_label = None
    best_hits = 0
    for kws, label in keyword_rules:
        hits = sum(len(re.findall(rf"\b{re.escape(kw)}\b", combined)) for kw in kws)
        if hits > best_hits:
            best_hits = hits
            best_label = label

    if best_label and best_hits >= 5:
        return best_label

    # Fallback: TF-IDF top 2 terms + dominant category
    vec = TfidfVectorizer(stop_words="english", max_features=50, token_pattern=r"(?u)\b[a-zA-Z]{3,}\b")
    try:
        mat = vec.fit_transform(texts)
        scores = np.asarray(mat.mean(axis=0)).ravel()
        terms = vec.get_feature_names_out()
        top_idx = scores.argsort()[::-1][:2]
        words = [re.sub(r"[^a-zA-Z]", "", terms[i]).title() for i in top_idx]
        words = [w for w in words if w]
        if words:
            return f"{dominant_cat}: {' & '.join(words)}"
    except Exception:
        pass
    return f"{dominant_cat} Cluster"


def cluster_complaints(df: pd.DataFrame) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray, Dict[int, str], str]:
    """
    Embeds complaint texts, runs KMeans clustering, computes centroids and short labels.
    Returns (df_with_cluster_id, embeddings, centroids, cluster_labels, embedding_mode).
    """
    df = df.copy()
    texts = df["complaint_text"].tolist()
    embeddings, emb_mode = embed_texts(texts)

    k = _choose_k(embeddings)
    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    raw_labels = km.fit_predict(embeddings)
    centroids = normalize(km.cluster_centers_, norm="l2").astype(np.float32)

    # Re-index cluster IDs by descending cluster size (0 = largest)
    counts = pd.Series(raw_labels).value_counts()
    remap = {old_id: new_id for new_id, old_id in enumerate(counts.index.tolist())}
    mapped_labels = [remap[int(c)] for c in raw_labels]

    ordered_centroids = np.zeros_like(centroids)
    for old_id, new_id in remap.items():
        ordered_centroids[new_id] = centroids[old_id]

    df["cluster_id"] = mapped_labels

    cluster_labels: Dict[int, str] = {}
    for cid in sorted(df["cluster_id"].unique()):
        sub = df[df["cluster_id"] == cid]
        cluster_labels[int(cid)] = _generate_cluster_label(
            sub["complaint_text"].tolist(),
            sub["category"].tolist(),
        )

    return df, embeddings, ordered_centroids, cluster_labels, emb_mode

