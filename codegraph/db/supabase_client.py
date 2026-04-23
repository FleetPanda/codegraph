import os
from typing import Optional, Dict, Any, List
import uuid
from datetime import datetime

try:
    from supabase import create_client, Client
except ImportError:
    raise ImportError("supabase-py is required. Install with: pip install supabase")


class SupabaseClient:
    """Client for interacting with Supabase PostgreSQL database."""

    def __init__(self, url: Optional[str] = None, key: Optional[str] = None):
        """
        Initialize Supabase client.

        Args:
            url: Supabase project URL (or SUPABASE_URL env var)
            key: Supabase service role key (or SUPABASE_KEY env var)
        """
        self.url = url or os.getenv("SUPABASE_URL")
        self.key = key or os.getenv("SUPABASE_KEY")

        if not self.url or not self.key:
            raise ValueError(
                "Supabase URL and key required. "
                "Set SUPABASE_URL and SUPABASE_KEY environment variables."
            )

        self.client: Client = create_client(self.url, self.key)

    # Repositories
    def create_repository(
        self, name: str, url: str = None, language: str = None
    ) -> Dict[str, Any]:
        """Create a new repository record."""
        data = {
            "id": str(uuid.uuid4()),
            "name": name,
            "url": url,
            "language": language,
            "analyzed_at": datetime.now().isoformat(),
            "created_at": datetime.now().isoformat(),
        }
        response = self.client.table("codegraph_repositories").insert([data]).execute()
        return response.data[0] if response.data else None

    def get_repository(self, repo_id: str) -> Optional[Dict[str, Any]]:
        """Get repository by ID."""
        response = (
            self.client.table("codegraph_repositories")
            .select("*")
            .eq("id", repo_id)
            .execute()
        )
        return response.data[0] if response.data else None

    def get_repository_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get repository by name."""
        response = (
            self.client.table("codegraph_repositories")
            .select("*")
            .eq("name", name)
            .execute()
        )
        return response.data[0] if response.data else None

    # Files
    def create_file(
        self, repo_id: str, file_path: str, language: str = None, content_hash: str = None
    ) -> Dict[str, Any]:
        """Create a new file record."""
        data = {
            "id": str(uuid.uuid4()),
            "repo_id": repo_id,
            "file_path": file_path,
            "language": language,
            "content_hash": content_hash,
            "created_at": datetime.now().isoformat(),
        }
        response = self.client.table("codegraph_files").insert([data]).execute()
        return response.data[0] if response.data else None

    def get_file(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get file by ID."""
        response = (
            self.client.table("codegraph_files").select("*").eq("id", file_id).execute()
        )
        return response.data[0] if response.data else None

    def list_files(self, repo_id: str) -> List[Dict[str, Any]]:
        """List all files in a repository."""
        response = (
            self.client.table("codegraph_files")
            .select("*")
            .eq("repo_id", repo_id)
            .execute()
        )
        return response.data

    # Nodes
    def create_node(
        self,
        file_id: str,
        name: str,
        node_type: str,
        line_start: int = None,
        line_end: int = None,
        signature: str = None,
        docstring: str = None,
    ) -> Dict[str, Any]:
        """Create a new code node."""
        data = {
            "id": str(uuid.uuid4()),
            "file_id": file_id,
            "name": name,
            "type": node_type,
            "line_start": line_start,
            "line_end": line_end,
            "signature": signature,
            "docstring": docstring,
            "created_at": datetime.now().isoformat(),
        }
        response = self.client.table("codegraph_nodes").insert([data]).execute()
        return response.data[0] if response.data else None

    def get_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Get node by ID."""
        response = (
            self.client.table("codegraph_nodes").select("*").eq("id", node_id).execute()
        )
        return response.data[0] if response.data else None

    def list_nodes_in_file(self, file_id: str) -> List[Dict[str, Any]]:
        """List all nodes in a file."""
        response = (
            self.client.table("codegraph_nodes")
            .select("*")
            .eq("file_id", file_id)
            .execute()
        )
        return response.data

    # Edges
    def create_edge(
        self, source_id: str, target_id: str, edge_type: str
    ) -> Dict[str, Any]:
        """Create a new edge (relationship) between nodes."""
        data = {
            "id": str(uuid.uuid4()),
            "source_id": source_id,
            "target_id": target_id,
            "edge_type": edge_type,
            "created_at": datetime.now().isoformat(),
        }
        response = self.client.table("codegraph_edges").insert([data]).execute()
        return response.data[0] if response.data else None

    def get_outgoing_edges(self, node_id: str) -> List[Dict[str, Any]]:
        """Get edges from a node (calls, defines, uses)."""
        response = (
            self.client.table("codegraph_edges")
            .select("*")
            .eq("source_id", node_id)
            .execute()
        )
        return response.data

    def get_incoming_edges(self, node_id: str) -> List[Dict[str, Any]]:
        """Get edges to a node (callers, usages)."""
        response = (
            self.client.table("codegraph_edges")
            .select("*")
            .eq("target_id", node_id)
            .execute()
        )
        return response.data

    # Features
    def create_feature(
        self,
        repo_id: str,
        method: str,
        endpoint: str,
        description: str = None,
        service: str = None,
    ) -> Dict[str, Any]:
        """Create a new API feature (endpoint)."""
        data = {
            "id": str(uuid.uuid4()),
            "repo_id": repo_id,
            "method": method,
            "endpoint": endpoint,
            "description": description,
            "service": service,
            "created_at": datetime.now().isoformat(),
        }
        response = self.client.table("features").insert([data]).execute()
        return response.data[0] if response.data else None

    def get_feature(self, feature_id: str) -> Optional[Dict[str, Any]]:
        """Get feature by ID."""
        response = (
            self.client.table("features").select("*").eq("id", feature_id).execute()
        )
        return response.data[0] if response.data else None

    def list_features(self, repo_id: str) -> List[Dict[str, Any]]:
        """List all features in a repository."""
        response = (
            self.client.table("features").select("*").eq("repo_id", repo_id).execute()
        )
        return response.data

    def get_feature_by_endpoint(
        self, repo_id: str, method: str, endpoint: str
    ) -> Optional[Dict[str, Any]]:
        """Get feature by method and endpoint."""
        response = (
            self.client.table("features")
            .select("*")
            .eq("repo_id", repo_id)
            .eq("method", method)
            .eq("endpoint", endpoint)
            .execute()
        )
        return response.data[0] if response.data else None

    # Feature implementations
    def create_feature_implementation(
        self,
        feature_id: str,
        node_id: str,
        implementation_type: str = None,
    ) -> Dict[str, Any]:
        """Link a code node to a feature implementation."""
        data = {
            "id": str(uuid.uuid4()),
            "feature_id": feature_id,
            "node_id": node_id,
            "implementation_type": implementation_type,
            "created_at": datetime.now().isoformat(),
        }
        response = self.client.table("feature_implementations").insert([data]).execute()
        return response.data[0] if response.data else None

    def get_feature_implementations(self, feature_id: str) -> List[Dict[str, Any]]:
        """Get all implementation nodes for a feature."""
        response = (
            self.client.table("feature_implementations")
            .select("*")
            .eq("feature_id", feature_id)
            .execute()
        )
        return response.data

    def get_implementations_for_node(self, node_id: str) -> List[Dict[str, Any]]:
        """Get all features implemented by a node."""
        response = (
            self.client.table("feature_implementations")
            .select("*")
            .eq("node_id", node_id)
            .execute()
        )
        return response.data

    # Embeddings
    def create_embedding(
        self,
        node_id: str,
        embedding: List[float],
        embedding_type: str = "code",
    ) -> Dict[str, Any]:
        """Create an embedding for a code node."""
        data = {
            "id": str(uuid.uuid4()),
            "node_id": node_id,
            "embedding": embedding,
            "embedding_type": embedding_type,
            "created_at": datetime.now().isoformat(),
        }
        response = self.client.table("embeddings").insert([data]).execute()
        return response.data[0] if response.data else None

    def get_embedding(self, node_id: str, embedding_type: str = "code") -> Optional[Dict[str, Any]]:
        """Get embedding for a node."""
        response = (
            self.client.table("embeddings")
            .select("*")
            .eq("node_id", node_id)
            .eq("embedding_type", embedding_type)
            .execute()
        )
        return response.data[0] if response.data else None

    def search_embeddings(
        self,
        query_embedding: List[float],
        limit: int = 10,
        match_threshold: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """Search for similar code using vector similarity."""
        # Using RPC for vector search
        response = self.client.rpc(
            "search_embeddings",
            {
                "query_embedding": query_embedding,
                "match_threshold": match_threshold,
                "match_count": limit,
            },
        ).execute()
        return response.data

    # Feature embeddings
    def create_feature_embedding(
        self,
        feature_id: str,
        embedding: List[float],
    ) -> Dict[str, Any]:
        """Create an embedding for a feature."""
        data = {
            "id": str(uuid.uuid4()),
            "feature_id": feature_id,
            "embedding": embedding,
            "created_at": datetime.now().isoformat(),
        }
        response = self.client.table("feature_embeddings").insert([data]).execute()
        return response.data[0] if response.data else None

    def search_feature_embeddings(
        self,
        query_embedding: List[float],
        limit: int = 10,
        match_threshold: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """Search for similar features using vector similarity."""
        response = self.client.rpc(
            "search_feature_embeddings",
            {
                "query_embedding": query_embedding,
                "match_threshold": match_threshold,
                "match_count": limit,
            },
        ).execute()
        return response.data

    # Helper methods
    def test_connection(self) -> bool:
        """Test connection to Supabase."""
        try:
            response = self.client.table("codegraph_repositories").select("id").limit(1).execute()
            return True
        except Exception as e:
            print(f"Connection test failed: {e}")
            return False

    def create_search_function(self) -> bool:
        """Create RPC functions for vector search."""
        try:
            # Create search_embeddings RPC function
            self.client.postgrest.rpc(
                "create_function_search_embeddings"
            ).execute()
            return True
        except Exception:
            # Functions might already exist, which is fine
            return True
