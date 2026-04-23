"""Populate Supabase with codegraph data and features."""

import hashlib
from pathlib import Path
from typing import Dict, List, Optional
from ..db import SupabaseClient
from ..db.models import (
    Repository,
    CodeFile,
    CodeNode,
    CodeEdge,
    Feature,
    FeatureImplementation,
    NodeType,
    EdgeType,
    HTTPMethod,
)
from ..graph import Graph, Node, Edge
from .feature_mapper import FeatureMapper


class CodegraphIndexer:
    """Index codegraph data into Supabase database."""

    def __init__(self, db_client: SupabaseClient):
        self.db = db_client
        self.feature_mapper = FeatureMapper()
        self.repo_id = None
        self.file_map = {}  # file_path -> file_id
        self.node_map = {}  # node.id -> node_db_id

    def index_repository(
        self,
        repo_name: str,
        repo_path: str,
        graph: Graph,
        repo_url: str = None,
        language: str = None,
    ) -> Dict[str, any]:
        """
        Index a repository with its codegraph.

        Args:
            repo_name: Name of repository
            repo_path: Path to repository
            graph: Codegraph Graph object
            repo_url: Optional git URL
            language: Primary language (auto-detected if None)

        Returns:
            Summary of indexed data
        """
        print(f"\n📦 Indexing repository: {repo_name}")

        # Create or get repository
        existing = self.db.get_repository_by_name(repo_name)
        if existing:
            self.repo_id = existing["id"]
            print(f"  Using existing repository {self.repo_id}")
        else:
            repo = self.db.create_repository(repo_name, repo_url, language)
            self.repo_id = repo["id"]
            print(f"  Created repository {self.repo_id}")

        # Index files from graph
        files_indexed = self._index_files(graph)
        print(f"  Indexed {files_indexed} files")

        # Index nodes from graph
        nodes_indexed = self._index_nodes(graph)
        print(f"  Indexed {nodes_indexed} code nodes")

        # Index edges (call graph)
        edges_indexed = self._index_edges(graph)
        print(f"  Indexed {edges_indexed} relationships")

        # Extract and index features
        features_indexed = self._index_features(repo_path)
        print(f"  Indexed {features_indexed} API endpoints")

        # Link features to implementations
        implementations_linked = self._link_feature_implementations()
        print(f"  Linked {implementations_linked} feature implementations")

        summary = {
            "repository_id": self.repo_id,
            "files": files_indexed,
            "nodes": nodes_indexed,
            "edges": edges_indexed,
            "features": features_indexed,
            "implementations": implementations_linked,
        }

        print(f"\n✓ Repository indexed successfully")
        return summary

    def _index_files(self, graph: Graph) -> int:
        """Index all files from graph."""
        count = 0
        seen_files = set()

        for node in graph.nodes.values():
            if node.file_path and node.file_path not in seen_files:
                seen_files.add(node.file_path)

                # Calculate file hash
                try:
                    with open(node.file_path, "rb") as f:
                        content_hash = hashlib.sha256(f.read()).hexdigest()
                except:
                    content_hash = None

                # Create file record
                file_rec = self.db.create_file(
                    repo_id=self.repo_id,
                    file_path=node.file_path,
                    language=node.language,
                    content_hash=content_hash,
                )

                self.file_map[node.file_path] = file_rec["id"]
                count += 1

        return count

    def _index_nodes(self, graph: Graph) -> int:
        """Index all code nodes from graph."""
        count = 0

        for graph_node in graph.nodes.values():
            # Get file ID
            file_id = self.file_map.get(graph_node.file_path)
            if not file_id:
                continue

            # Create node record
            node_rec = self.db.create_node(
                file_id=file_id,
                name=graph_node.name,
                node_type=graph_node.type.value if hasattr(graph_node.type, "value") else graph_node.type,
                line_start=graph_node.line_start,
                line_end=graph_node.line_end,
                signature=getattr(graph_node, "signature", None),
                docstring=getattr(graph_node, "docstring", None),
            )

            self.node_map[graph_node.id] = node_rec["id"]
            count += 1

        return count

    def _index_edges(self, graph: Graph) -> int:
        """Index all edges (relationships) from graph."""
        count = 0

        for edge in graph.edges:
            source_db_id = self.node_map.get(edge.source_id)
            target_db_id = self.node_map.get(edge.target_id)

            if source_db_id and target_db_id:
                self.db.create_edge(
                    source_id=source_db_id,
                    target_id=target_db_id,
                    edge_type=edge.type.value if hasattr(edge.type, "value") else edge.type,
                )
                count += 1

        return count

    def _index_features(self, repo_path: str) -> int:
        """Extract and index API features (endpoints) from repository."""
        count = 0

        try:
            features = self.feature_mapper.map_features(repo_path)

            for feature_data in features:
                method = feature_data["method"]
                endpoint = feature_data["endpoint"]

                # Check if already exists
                existing = self.db.get_feature_by_endpoint(self.repo_id, method, endpoint)
                if existing:
                    continue

                # Infer service
                service = self.feature_mapper.infer_service_name(endpoint, method)
                description = self.feature_mapper.generate_description(method, endpoint)

                # Create feature
                feature = self.db.create_feature(
                    repo_id=self.repo_id,
                    method=method,
                    endpoint=endpoint,
                    description=description,
                    service=service,
                )

                count += 1

        except Exception as e:
            print(f"  ⚠ Error extracting features: {e}")

        return count

    def _link_feature_implementations(self) -> int:
        """Link API features to their implementation code."""
        count = 0

        try:
            features = self.db.list_features(self.repo_id)

            for feature in features:
                # Try to find handler node in graph
                # Simple heuristic: look for function with endpoint in name or nearby
                endpoint = feature["endpoint"].lower()
                parts = endpoint.strip("/").split("/")

                # Search for nodes matching the endpoint
                for graph_node_id, db_node_id in self.node_map.items():
                    # Check if node name matches endpoint parts
                    if any(part.lower() in graph_node_id.lower() for part in parts):
                        try:
                            self.db.create_feature_implementation(
                                feature_id=feature["id"],
                                node_id=db_node_id,
                                implementation_type="handler",
                            )
                            count += 1
                            break
                        except:
                            pass

        except Exception as e:
            print(f"  ⚠ Error linking implementations: {e}")

        return count

    def bulk_index(self, repos: List[Dict[str, any]]) -> Dict[str, any]:
        """
        Index multiple repositories.

        Args:
            repos: List of {repo_name, repo_path, graph, repo_url, language}

        Returns:
            Summary with total counts
        """
        total_summary = {
            "repositories": 0,
            "files": 0,
            "nodes": 0,
            "edges": 0,
            "features": 0,
            "implementations": 0,
        }

        for repo_data in repos:
            summary = self.index_repository(
                repo_name=repo_data["repo_name"],
                repo_path=repo_data["repo_path"],
                graph=repo_data["graph"],
                repo_url=repo_data.get("repo_url"),
                language=repo_data.get("language"),
            )

            total_summary["repositories"] += 1
            total_summary["files"] += summary["files"]
            total_summary["nodes"] += summary["nodes"]
            total_summary["edges"] += summary["edges"]
            total_summary["features"] += summary["features"]
            total_summary["implementations"] += summary["implementations"]

        return total_summary

    def clear_repository(self, repo_name: str) -> bool:
        """Delete all data for a repository (useful for re-indexing)."""
        try:
            repo = self.db.get_repository_by_name(repo_name)
            if not repo:
                return False

            # Note: Cascading deletes should handle this
            # Would need to use raw SQL or delete in correct order
            print(f"Repository {repo_name} would be deleted (cascade not yet implemented)")
            return True
        except Exception as e:
            print(f"Error clearing repository: {e}")
            return False
