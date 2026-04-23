"""FastAPI application with semantic search integration."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

from codegraph.graph.graph_model import Graph
from codegraph.db import SupabaseClient
from .semantic_routes import create_semantic_router
from .app import create_app as create_base_app


def create_app_with_semantic(
    graph: Graph,
    db_client: Optional[SupabaseClient] = None,
    repo_id: Optional[str] = None,
) -> FastAPI:
    """
    Create FastAPI application with semantic search integration.

    Args:
        graph: Codegraph Graph object
        db_client: Supabase client (optional, for semantic search)
        repo_id: Repository ID in Supabase (required if db_client provided)

    Returns:
        Configured FastAPI application
    """
    # Create base app with graph analysis
    app = create_base_app(graph)

    # Update version
    app.title = "Codegraph API with Semantic Search"
    app.version = "0.2.0"

    # Add semantic routes if database client provided
    if db_client and repo_id:
        try:
            semantic_router = create_semantic_router(db_client, repo_id)
            app.include_router(semantic_router)

            # Update description
            app.description = (
                "Code graph analysis with semantic search, feature mapping, and impact analysis"
            )
        except Exception as e:
            print(f"Warning: Could not add semantic routes: {e}")
    else:
        app.description = "Code graph analysis API"

    # Add documentation endpoint
    @app.get("/api/info")
    def get_info():
        """Get API information."""
        info = {
            "name": app.title,
            "version": app.version,
            "description": app.description,
            "endpoints": {
                "code_analysis": [
                    "GET /api/graph",
                    "GET /api/node/{node_id}",
                    "GET /api/functions",
                    "GET /api/classes",
                    "POST /api/search",
                    "POST /api/callchain",
                    "POST /api/callers",
                    "GET /api/callpaths",
                    "POST /api/impact",
                ],
            },
        }

        if db_client and repo_id:
            info["endpoints"]["semantic_search"] = [
                "POST /api/semantic/search/keyword",
                "POST /api/semantic/search/semantic",
                "POST /api/semantic/search/hybrid",
                "POST /api/semantic/features",
                "GET /api/semantic/features/{feature_id}",
                "POST /api/semantic/analyze/feature",
                "POST /api/semantic/analyze/impact",
                "GET /api/semantic/related/{node_id}",
                "GET /api/semantic/health",
            ]

        return info

    return app
