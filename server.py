#!/usr/bin/env python3
"""
Codegraph Semantic API Server
Starts the FastAPI server with semantic search and feature discovery
"""

import uvicorn
import os
import sys
from pathlib import Path

from codegraph.graph.builder import GraphBuilder
from codegraph.db.supabase_client import SupabaseClient
from codegraph.server.semantic_app import create_app_with_semantic


def main():
    # Get repository path from environment or use default
    repo_path = os.getenv("CODEGRAPH_REPO_PATH", "/Users/arnavmahajan/Documents/Claude/fabro")
    repo_id = os.getenv("CODEGRAPH_REPO_ID", "4d2b360b-fa98-4626-b429-43adb2f13a71")

    print(f"🔧 Building codegraph for {repo_path}...")
    builder = GraphBuilder()
    graph = builder.analyze_directory(repo_path)
    print(f"✓ Analyzed {len(graph.nodes)} nodes, {len(graph.edges)} edges")

    # Connect to Supabase
    print("🔗 Connecting to Supabase...")
    try:
        db = SupabaseClient()
        db.test_connection()
        print("✓ Connected to Supabase")
    except Exception as e:
        print(f"⚠️  Supabase connection failed: {e}")
        print("   Running without semantic search (basic graph API only)")
        db = None

    # Create app
    print("🚀 Creating FastAPI application...")
    app = create_app_with_semantic(graph=graph, db_client=db, repo_id=repo_id)

    # Start server
    host = os.getenv("CODEGRAPH_HOST", "0.0.0.0")
    port = int(os.getenv("CODEGRAPH_PORT", "8000"))

    print(f"\n✨ Starting server at http://{host}:{port}")
    print(f"📚 Docs: http://{host}:{port}/docs")
    print(f"📖 ReDoc: http://{host}:{port}/redoc\n")

    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=os.getenv("CODEGRAPH_RELOAD", "false").lower() == "true",
        log_level="info",
    )


if __name__ == "__main__":
    main()
