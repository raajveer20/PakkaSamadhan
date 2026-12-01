"""
Precomputes embeddings, clusters, repeat metrics, alerts, and root-cause summaries
into backend/data/cache so the FastAPI dashboard boots instantaneously.

Usage:
    python scripts/precompute.py
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from services.pipeline_service import run_full_pipeline  # noqa: E402


if __name__ == "__main__":
    st = run_full_pipeline(use_seed=False)
    print(
        f"Precomputed {st.summary['total_complaints']} complaints | "
        f"{st.summary['recurring_issues_count']} clusters | "
        f"{st.summary['open_alerts_count']} alerts | "
        f"embeddings={st.embedding_mode} | llm={st.llm_mode}"
    )

