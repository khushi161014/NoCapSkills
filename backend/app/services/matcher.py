import json
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings
from app.services.normalizer import CanonicalSkill


class SemanticSkillMatcher:
    """
    Hybrid explainable matcher:
    1. Exact / normalized canonical ID match -> 1.0
    2. Semantic similarity match via SentenceTransformer (or TF-IDF fallback) -> 0.75 * sim when sim >= threshold
    Enforces negative-pair disambiguation guards to prevent false positives (e.g., Java vs JavaScript).
    """

    _shared_st_model = None
    _st_load_attempted = False

    def __init__(self, skills: list[CanonicalSkill], negative_pairs: list[tuple[str, str]] | None = None):
        self.skills = {s.id: s for s in skills}
        self.skill_ids = [s.id for s in skills]
        self.negative_pairs: set[frozenset[str]] = {
            frozenset(pair) for pair in (negative_pairs or self._load_negative_pairs())
        }
        self._skill_texts = [
            f"{s.name}. Category: {s.category}. Keywords: {', '.join(s.aliases[:6])}. {s.description}"
            for s in skills
        ]
        self._embeddings: np.ndarray | None = None
        self._tfidf_vectorizer: TfidfVectorizer | None = None
        self._tfidf_matrix = None
        self.backend_mode = "tfidf_fallback"

        self._init_vectors()

    @staticmethod
    def _load_negative_pairs() -> list[list[str]]:
        taxonomy_path = Path(settings.data_dir) / "skills_taxonomy.json"
        if taxonomy_path.exists():
            with taxonomy_path.open("r", encoding="utf-8") as f:
                return json.load(f).get("negative_pairs", [])
        return []

    @classmethod
    def _get_sentence_transformer(cls):
        if cls._st_load_attempted:
            return cls._shared_st_model
        cls._st_load_attempted = True
        if not settings.enable_semantic_model:
            return None
        try:
            from sentence_transformers import SentenceTransformer

            cls._shared_st_model = SentenceTransformer(settings.embedding_model, local_files_only=False)
        except Exception:
            cls._shared_st_model = None
        return cls._shared_st_model

    def _init_vectors(self):
        if not self.skill_ids:
            return
        model = self._get_sentence_transformer()
        if model is not None:
            try:
                vecs = model.encode(self._skill_texts, normalize_embeddings=True, show_progress_bar=False)
                self._embeddings = np.asarray(vecs, dtype=np.float32)
                self.backend_mode = f"sentence_transformers:{settings.embedding_model}"
                return
            except Exception:
                pass

        # Deterministic offline fallback using word + char_wb TF-IDF
        self._tfidf_vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        self._tfidf_matrix = self._tfidf_vectorizer.fit_transform(self._skill_texts)
        self.backend_mode = "tfidf_fallback"

    def similarity_between_skills(self, skill_a: str, skill_b: str) -> float:
        if skill_a == skill_b:
            return 1.0
        if frozenset({skill_a, skill_b}) in self.negative_pairs:
            return 0.0
        if skill_a not in self.skills or skill_b not in self.skills:
            return 0.0

        idx_a = self.skill_ids.index(skill_a)
        idx_b = self.skill_ids.index(skill_b)

        if self._embeddings is not None:
            sim = float(np.dot(self._embeddings[idx_a], self._embeddings[idx_b]))
            return max(0.0, min(1.0, sim))

        if self._tfidf_matrix is not None:
            sim = float(cosine_similarity(self._tfidf_matrix[idx_a], self._tfidf_matrix[idx_b])[0, 0])
            return max(0.0, min(1.0, sim))

        return 0.0

    def match_phrase_to_skills(self, phrase: str, top_k: int = 2, min_similarity: float = 0.68) -> list[tuple[str, float]]:
        if not phrase.strip() or not self.skill_ids:
            return []

        if self._embeddings is not None:
            model = self._get_sentence_transformer()
            if model is not None:
                q_vec = np.asarray(model.encode([phrase], normalize_embeddings=True, show_progress_bar=False)[0])
                sims = np.dot(self._embeddings, q_vec)
            else:
                return []
        elif self._tfidf_vectorizer is not None and self._tfidf_matrix is not None:
            q_vec = self._tfidf_vectorizer.transform([phrase])
            sims = cosine_similarity(self._tfidf_matrix, q_vec).ravel()
        else:
            return []

        top_indices = np.argsort(sims)[::-1][:top_k]
        results: list[tuple[str, float]] = []
        for idx in top_indices:
            score = float(sims[idx])
            if score >= min_similarity:
                results.append((self.skill_ids[idx], round(score, 3)))
        return results

    def find_best_skill_match(
        self,
        required_skill_id: str,
        student_skill_ids: set[str],
        threshold: float | None = None,
    ) -> tuple[str, float, str | None, float | None]:
        """
        Returns (status, match_score, matched_via_skill_id, raw_similarity).
        status in {"matched", "semantic_match", "missing"}.
        """
        if required_skill_id in student_skill_ids:
            return ("matched", 1.0, required_skill_id, 1.0)

        sim_threshold = threshold if threshold is not None else settings.semantic_threshold
        best_sim = 0.0
        best_sid: str | None = None

        for owned_sid in student_skill_ids:
            sim = self.similarity_between_skills(owned_sid, required_skill_id)
            if sim > best_sim:
                best_sim = sim
                best_sid = owned_sid

        if best_sid is not None and best_sim >= sim_threshold:
            # Semantic credit is transparently bounded at 0.75 * similarity so exact matches always rank higher.
            credit = round(min(0.85, 0.75 * best_sim), 3)
            return ("semantic_match", credit, best_sid, round(best_sim, 3))

        return ("missing", 0.0, None, None)
