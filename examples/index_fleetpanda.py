#!/usr/bin/env python3
"""
Example: Index FleetPanda repository with Codegraph and Supabase.

This script demonstrates the full Phase 4 workflow:
1. Analyze a repository with Codegraph
2. Populate Supabase with the analysis
3. Generate embeddings for semantic search
4. Perform hybrid queries

Usage:
    python examples/index_fleetpanda.py /path/to/fleetpanda

Prerequisites:
    - Supabase project set up with schema
    - Environment variables: SUPABASE_URL, SUPABASE_KEY, OPENAI_API_KEY
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from codegraph.graph import GraphBuilder
from codegraph.db import SupabaseClient
from codegraph.semantic import CodegraphIndexer, EmbeddingsGenerator, QueryEngine


def main(repo_path: str):
    """Full indexing workflow."""

    repo_path = Path(repo_path).resolve()

    if not repo_path.exists():
        print(f"✗ Repository path not found: {repo_path}")
        return

    print(f"🚀 Codegraph + Supabase Indexing Workflow")
    print(f"📁 Repository: {repo_path}")
    print()

    # Step 1: Build codegraph from repository
    print("Step 1: Analyzing repository with Codegraph...")
    try:
        builder = GraphBuilder()
        graph = builder.analyze_directory(str(repo_path))
        print(f"  ✓ Found {len(graph.nodes)} nodes, {len(graph.edges)} edges")
    except Exception as e:
        print(f"  ✗ Error building graph: {e}")
        return

    # Step 2: Connect to Supabase
    print("\nStep 2: Connecting to Supabase...")
    try:
        db = SupabaseClient()
        if db.test_connection():
            print(f"  ✓ Connected to Supabase")
        else:
            print(f"  ✗ Connection failed")
            return
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return

    # Step 3: Index repository data
    print("\nStep 3: Indexing repository data...")
    try:
        indexer = CodegraphIndexer(db)
        summary = indexer.index_repository(
            repo_name="fleetpanda",
            repo_path=str(repo_path),
            graph=graph,
            repo_url="https://github.com/fleetpanda/fleetpanda",
            language="typescript",
        )
        print(f"  ✓ Indexed {summary['nodes']} nodes, {summary['features']} features")
    except Exception as e:
        print(f"  ✗ Error indexing: {e}")
        return

    repo_id = summary["repository_id"]

    # Step 4: Generate embeddings
    print("\nStep 4: Generating semantic embeddings...")
    try:
        embeddings = EmbeddingsGenerator(db)

        # Test OpenAI connection
        if not embeddings.test_embedding():
            print("  ⚠ OpenAI connection failed, skipping embeddings")
        else:
            # Generate node embeddings
            node_results = embeddings.embed_all_nodes(repo_id)
            print(f"  ✓ Embedded {node_results['embedded']} nodes")

            # Generate feature embeddings
            feature_results = embeddings.embed_all_features(repo_id)
            print(f"  ✓ Embedded {feature_results['embedded']} features")

    except Exception as e:
        print(f"  ⚠ Embedding error: {e}")

    # Step 5: Example queries
    print("\nStep 5: Performing example queries...")
    try:
        engine = QueryEngine(db)

        # Query 1: Search features
        print("\n  📌 Searching for 'dispatch' endpoints:")
        features = engine.search_features(repo_id, "dispatch", limit=5)
        for feature in features[:3]:
            print(
                f"    • {feature['method']:6} {feature['endpoint']:30} ({feature.get('service', 'N/A')})"
            )

        # Query 2: Keyword search
        print("\n  📌 Searching code for 'authenticate':")
        code = engine.search_code_by_keyword(repo_id, "authenticate", limit=5)
        for node in code[:3]:
            print(f"    • {node['name']} ({node['type']})")

        # Query 3: Feature implementation
        if features:
            feature = features[0]
            print(f"\n  📌 Implementation of {feature['endpoint']}:")
            impls = engine.get_feature_implementation(feature["id"])
            for impl in impls[:3]:
                print(f"    • Node: {impl['node_id'][:8]}... ({impl.get('implementation_type', 'unknown')})")

    except Exception as e:
        print(f"  ✗ Query error: {e}")

    # Summary
    print("\n" + "=" * 60)
    print("✓ Indexing complete!")
    print(f"\nNext steps:")
    print(f"  1. Explore data: Use QueryEngine for semantic search")
    print(f"  2. Analyze features: Call engine.analyze_feature(feature_id)")
    print(f"  3. Impact analysis: Call engine.find_impact(node_id)")
    print(f"  4. API integration: Add query endpoints to FastAPI server")
    print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} /path/to/repository")
        print(f"\nExample: {sys.argv[0]} ~/projects/fleetpanda")
        sys.exit(1)

    main(sys.argv[1])
