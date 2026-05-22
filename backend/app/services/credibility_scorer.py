from __future__ import annotations
from typing import Any


class CredibilityScorer:
    """Score source and document credibility."""

    @staticmethod
    def score_source_credibility(
        corroboration_count: int,
        source_type: str,
        document_type_diversity: int,
        consistency_score: float = 0.8,
    ) -> int:
        """Score source credibility 0-100."""
        score = 0

        corroboration_weights = {
            0: 10,
            1: 30,
            2: 45,
            3: 60,
            4: 75,
            5: 90,
        }
        score += corroboration_weights.get(min(corroboration_count, 5), 90)

        source_type_weights = {
            "confidential": 40,
            "public": 70,
            "leaked": 50,
            "official": 85,
        }
        score += source_type_weights.get(source_type, 50)

        diversity_score = min(document_type_diversity * 10, 30)
        score += diversity_score

        consistency_contribution = int(consistency_score * 20)
        score += consistency_contribution

        return min(int(score / 4), 100)

    @staticmethod
    def score_document_credibility(
        source_credibility: int,
        doc_type: str,
        recency_days: int,
        internal_consistency: float = 0.8,
        entity_corroboration: int = 0,
    ) -> int:
        """Score document credibility 0-100."""
        score = source_credibility

        doc_type_adjustments = {
            "court_filing": 15,
            "financial_record": 10,
            "correspondence": 5,
            "leaked_doc": -10,
            "public_record": 8,
            "interview_transcript": 5,
        }
        score += doc_type_adjustments.get(doc_type, 0)

        if recency_days <= 30:
            score += 10
        elif recency_days <= 180:
            score += 5
        elif recency_days <= 365:
            score += 2
        else:
            score -= 5

        score += int(internal_consistency * 10)
        score += min(entity_corroboration * 5, 20)

        return min(max(score, 0), 100)

    @staticmethod
    def compute_consensus_score(credibility_scores: list[int]) -> int:
        """Compute consensus credibility from multiple scores."""
        if not credibility_scores:
            return 50
        return int(sum(credibility_scores) / len(credibility_scores))

    @staticmethod
    def get_credibility_color(score: int) -> str:
        """Get color coding for credibility score."""
        if score < 40:
            return "red"
        elif score < 70:
            return "yellow"
        else:
            return "green"

    @staticmethod
    def get_credibility_label(score: int) -> str:
        """Get text label for credibility score."""
        if score < 30:
            return "very_low"
        elif score < 50:
            return "low"
        elif score < 70:
            return "moderate"
        elif score < 85:
            return "high"
        else:
            return "very_high"
