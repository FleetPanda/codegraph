"""Query engine for hybrid search (keyword + semantic)."""

from typing import List, Dict, Optional, Tuple
from ..db import SupabaseClient


class QueryEngine:
    """Hybrid search: keyword matching + semantic vector search."""

    def __init__(self, db_client: SupabaseClient):
        self.db = db_client

    def search_code_by_keyword(
        self,
        repo_id: str,
        query: str,
        node_type: Optional[str] = None,
        limit: int = 20,
    ) -> List[Dict[str, any]]:
        """
        Search code by keyword using full-text search.

        Args:
            repo_id: Repository ID
            query: Search query
            node_type: Filter by node type (function, class, etc)
            limit: Max results

        Returns:
            List of matching nodes
        """
        try:
            # This would use the GIN index we created
            # For now, simulate with client-side search
            files = self.db.list_files(repo_id)

            results = []
            for file in files:
                nodes = self.db.list_nodes_in_file(file["id"])
                for node in nodes:
                    if query.lower() in node["name"].lower():
                        if node_type and node["type"] != node_type:
                            continue
                        results.append(node)

            return results[:limit]

        except Exception as e:
            print(f"Keyword search error: {e}")
            return []

    def search_code_by_semantics(
        self,
        repo_id: str,
        query_embedding: List[float],
        limit: int = 10,
        match_threshold: float = 0.5,
    ) -> List[Dict[str, any]]:
        """
        Search code using semantic embeddings (vector similarity).

        Args:
            repo_id: Repository ID
            query_embedding: Query vector
            limit: Max results
            match_threshold: Similarity threshold (0-1)

        Returns:
            List of similar code nodes
        """
        try:
            # This uses the IVFFlat index on embeddings
            results = self.db.search_embeddings(
                query_embedding=query_embedding,
                match_threshold=match_threshold,
                limit=limit,
            )
            return results
        except Exception as e:
            print(f"Semantic search error: {e}")
            return []

    def hybrid_search(
        self,
        repo_id: str,
        query: str,
        query_embedding: List[float],
        limit: int = 20,
        keyword_weight: float = 0.3,
        semantic_weight: float = 0.7,
    ) -> List[Dict[str, any]]:
        """
        Hybrid search combining keyword and semantic results.

        Args:
            repo_id: Repository ID
            query: Text query
            query_embedding: Query vector
            limit: Max results
            keyword_weight: Weight for keyword results
            semantic_weight: Weight for semantic results

        Returns:
            Ranked list of results
        """
        # Get keyword results
        keyword_results = self.search_code_by_keyword(repo_id, query, limit=limit * 2)

        # Get semantic results
        semantic_results = self.search_code_by_semantics(
            repo_id,
            query_embedding,
            limit=limit * 2,
        )

        # Combine with weighted ranking
        combined = {}
        score_map = {}

        for i, result in enumerate(keyword_results):
            node_id = result["id"]
            score = (1 - i / max(len(keyword_results), 1)) * keyword_weight
            combined[node_id] = result
            score_map[node_id] = score

        for i, result in enumerate(semantic_results):
            node_id = result.get("node_id", result.get("id"))
            semantic_score = (1 - i / max(len(semantic_results), 1)) * semantic_weight
            if node_id in score_map:
                score_map[node_id] += semantic_score
            else:
                score_map[node_id] = semantic_score
                combined[node_id] = result

        # Sort by combined score
        ranked = sorted(
            combined.items(),
            key=lambda x: score_map[x[0]],
            reverse=True,
        )

        return [result for _, result in ranked[:limit]]

    def find_related_code(
        self,
        node_id: str,
        relation_type: Optional[str] = None,
        depth: int = 1,
    ) -> List[Dict[str, any]]:
        """
        Find related code (callers, callees, definitions).

        Args:
            node_id: Node ID
            relation_type: Filter by edge type (calls, defines, etc)
            depth: How many levels deep to search

        Returns:
            List of related nodes
        """
        try:
            related = []
            visited = {node_id}

            # Get outgoing edges
            outgoing = self.db.get_outgoing_edges(node_id)
            for edge in outgoing:
                if relation_type and edge["edge_type"] != relation_type:
                    continue
                related.append(edge)
                visited.add(edge["target_id"])

            # Get incoming edges
            incoming = self.db.get_incoming_edges(node_id)
            for edge in incoming:
                if relation_type and edge["edge_type"] != relation_type:
                    continue
                related.append(edge)
                visited.add(edge["source_id"])

            return related

        except Exception as e:
            print(f"Error finding related code: {e}")
            return []

    def find_impact(
        self,
        node_id: str,
        max_depth: int = 3,
    ) -> Dict[str, any]:
        """
        Find all code that could be affected by changes to a node.

        Args:
            node_id: Node ID to analyze
            max_depth: Max graph traversal depth

        Returns:
            Impact analysis results
        """
        impacted = set()
        to_visit = [(node_id, 0)]
        visited = set()

        try:
            while to_visit:
                current_id, depth = to_visit.pop(0)

                if current_id in visited or depth > max_depth:
                    continue

                visited.add(current_id)

                # Find all nodes that call this node
                incoming = self.db.get_incoming_edges(current_id)
                for edge in incoming:
                    if edge["edge_type"] == "calls":
                        caller_id = edge["source_id"]
                        impacted.add(caller_id)
                        to_visit.append((caller_id, depth + 1))

            return {
                "node_id": node_id,
                "impacted_nodes": len(impacted),
                "nodes": list(impacted),
                "depth": max_depth,
            }

        except Exception as e:
            print(f"Error analyzing impact: {e}")
            return {"error": str(e)}

    def search_features(
        self,
        repo_id: str,
        query: str,
        limit: int = 10,
    ) -> List[Dict[str, any]]:
        """
        Search for API features by endpoint or description.

        Args:
            repo_id: Repository ID
            query: Search query
            limit: Max results

        Returns:
            List of matching features
        """
        try:
            features = self.db.list_features(repo_id)

            results = []
            for feature in features:
                # Match on endpoint or description
                if (
                    query.lower() in feature["endpoint"].lower()
                    or (feature.get("description") and query.lower() in feature.get("description", "").lower())
                ):
                    results.append(feature)

            return results[:limit]

        except Exception as e:
            print(f"Feature search error: {e}")
            return []

    def get_feature_implementation(
        self,
        feature_id: str,
    ) -> List[Dict[str, any]]:
        """
        Get implementation code for a feature.

        Args:
            feature_id: Feature ID

        Returns:
            List of implementation nodes
        """
        try:
            implementations = self.db.get_feature_implementations(feature_id)
            return implementations
        except Exception as e:
            print(f"Error getting implementation: {e}")
            return []

    def analyze_feature(
        self,
        feature_id: str,
    ) -> Dict[str, any]:
        """
        Comprehensive analysis of a feature.

        Args:
            feature_id: Feature ID

        Returns:
            Detailed feature analysis
        """
        try:
            feature = self.db.get_feature(feature_id)
            if not feature:
                return {"error": "Feature not found"}

            implementations = self.get_feature_implementation(feature_id)

            impact = {}
            for impl in implementations:
                node_impact = self.find_impact(impl["node_id"])
                impact[impl["node_id"]] = node_impact

            return {
                "feature": feature,
                "implementations": implementations,
                "impact_analysis": impact,
            }

        except Exception as e:
            print(f"Error analyzing feature: {e}")
            return {"error": str(e)}
