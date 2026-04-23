"""Semantic search and feature analysis routes for FastAPI."""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
from ..db import SupabaseClient
from ..semantic import QueryEngine, EmbeddingsGenerator


class SemanticSearchRequest(BaseModel):
    """Request for semantic code search."""
    query: str
    limit: int = 10
    include_semantic: bool = True


class FeatureSearchRequest(BaseModel):
    """Request for API feature search."""
    query: str
    limit: int = 10


class ImpactAnalysisRequest(BaseModel):
    """Request for impact analysis of a code node."""
    node_id: str
    max_depth: int = 3


class FeatureAnalysisRequest(BaseModel):
    """Request for detailed feature analysis."""
    feature_id: str


class HybridSearchRequest(BaseModel):
    """Request for hybrid keyword + semantic search."""
    query: str
    limit: int = 20
    keyword_weight: float = 0.3
    semantic_weight: float = 0.7


def create_semantic_router(
    db_client: SupabaseClient,
    repo_id: str,
) -> APIRouter:
    """
    Create semantic search routes.

    Args:
        db_client: Supabase client
        repo_id: Repository ID to search

    Returns:
        APIRouter with semantic endpoints
    """
    router = APIRouter(prefix="/api/semantic", tags=["semantic"])

    # Initialize components
    query_engine = QueryEngine(db_client)
    try:
        embeddings_gen = EmbeddingsGenerator(db_client)
        has_embeddings = True
    except Exception:
        has_embeddings = False

    # ── Feature Search ─────────────────────────────────────────────────
    @router.post("/features")
    def search_features(request: FeatureSearchRequest):
        """Search for API features (endpoints)."""
        try:
            features = query_engine.search_features(
                repo_id=repo_id,
                query=request.query,
                limit=request.limit,
            )

            return {
                "query": request.query,
                "count": len(features),
                "features": features,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # ── Code Keyword Search ────────────────────────────────────────────
    @router.post("/search/keyword")
    def search_keyword(request: SemanticSearchRequest):
        """Search code by keyword."""
        try:
            results = query_engine.search_code_by_keyword(
                repo_id=repo_id,
                query=request.query,
                limit=request.limit,
            )

            return {
                "query": request.query,
                "search_type": "keyword",
                "count": len(results),
                "results": results,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # ── Code Semantic Search ───────────────────────────────────────────
    @router.post("/search/semantic")
    def search_semantic(request: SemanticSearchRequest):
        """Search code semantically (requires embeddings)."""
        if not has_embeddings:
            raise HTTPException(
                status_code=501,
                detail="Semantic search not available: OpenAI API not configured",
            )

        try:
            # Generate query embedding
            query_embedding = embeddings_gen.generate_embedding(request.query)

            results = query_engine.search_code_by_semantics(
                repo_id=repo_id,
                query_embedding=query_embedding,
                limit=request.limit,
            )

            return {
                "query": request.query,
                "search_type": "semantic",
                "count": len(results),
                "results": results,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # ── Hybrid Search ──────────────────────────────────────────────────
    @router.post("/search/hybrid")
    def search_hybrid(request: HybridSearchRequest):
        """Hybrid search combining keyword and semantic."""
        if not has_embeddings:
            raise HTTPException(
                status_code=501,
                detail="Hybrid search not available: OpenAI API not configured",
            )

        try:
            # Generate query embedding
            query_embedding = embeddings_gen.generate_embedding(request.query)

            results = query_engine.hybrid_search(
                repo_id=repo_id,
                query=request.query,
                query_embedding=query_embedding,
                limit=request.limit,
                keyword_weight=request.keyword_weight,
                semantic_weight=request.semantic_weight,
            )

            return {
                "query": request.query,
                "search_type": "hybrid",
                "count": len(results),
                "results": results,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # ── Feature Details ────────────────────────────────────────────────
    @router.get("/features/{feature_id}")
    def get_feature(feature_id: str):
        """Get detailed information about a feature."""
        try:
            feature = db_client.get_feature(feature_id)
            if not feature:
                raise HTTPException(status_code=404, detail="Feature not found")

            implementations = query_engine.get_feature_implementation(feature_id)

            return {
                "feature": feature,
                "implementations": implementations,
            }
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # ── Feature Analysis ───────────────────────────────────────────────
    @router.post("/analyze/feature")
    def analyze_feature(request: FeatureAnalysisRequest):
        """Detailed analysis of a feature including impact."""
        try:
            analysis = query_engine.analyze_feature(request.feature_id)

            if "error" in analysis:
                raise HTTPException(status_code=404, detail=analysis["error"])

            return analysis
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # ── Impact Analysis ────────────────────────────────────────────────
    @router.post("/analyze/impact")
    def analyze_impact(request: ImpactAnalysisRequest):
        """Analyze impact of changing a code node."""
        try:
            impact = query_engine.find_impact(
                node_id=request.node_id,
                max_depth=request.max_depth,
            )

            if "error" in impact:
                raise HTTPException(status_code=404, detail=impact["error"])

            return impact
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # ── Related Code ───────────────────────────────────────────────────
    @router.get("/related/{node_id}")
    def get_related(node_id: str, relation_type: Optional[str] = None):
        """Get code related to a node (callers, callees, definitions)."""
        try:
            related = query_engine.find_related_code(
                node_id=node_id,
                relation_type=relation_type,
            )

            return {
                "node_id": node_id,
                "relation_type": relation_type,
                "count": len(related),
                "related": related,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # ── Stats & Health ─────────────────────────────────────────────────
    @router.get("/health")
    def semantic_health():
        """Check semantic layer health."""
        try:
            features = db_client.list_features(repo_id)
            files = db_client.list_files(repo_id)

            stats = {
                "status": "ok",
                "repository_id": repo_id,
                "features_count": len(features),
                "files_count": len(files),
                "semantic_enabled": has_embeddings,
            }

            return stats
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
            }

    return router
