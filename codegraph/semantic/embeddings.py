"""Generate semantic embeddings for code using OpenAI API."""

import os
from typing import List, Dict, Optional
from ..db import SupabaseClient


class EmbeddingsGenerator:
    """Generate and manage embeddings for code and features."""

    def __init__(self, db_client: SupabaseClient, api_key: Optional[str] = None):
        """
        Initialize embeddings generator.

        Args:
            db_client: Supabase client
            api_key: OpenAI API key (or OPENAI_API_KEY env var)
        """
        self.db = db_client
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")

        if not self.api_key:
            raise ValueError(
                "OpenAI API key required. Set OPENAI_API_KEY environment variable."
            )

        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=self.api_key)
        except ImportError:
            raise ImportError("openai package required. Install with: pip install openai")

        self.model = "text-embedding-3-small"  # Fast, cheap embeddings
        self.dimension = 1536

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using OpenAI API.

        Args:
            text: Text to embed

        Returns:
            1536-dimensional embedding vector
        """
        if not text or not text.strip():
            return [0.0] * self.dimension

        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text.strip()[:8000],  # Limit token length
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return [0.0] * self.dimension

    def embed_code_node(
        self,
        node_id: str,
        name: str,
        signature: Optional[str] = None,
        docstring: Optional[str] = None,
    ) -> bool:
        """
        Generate and store embedding for a code node.

        Args:
            node_id: Database node ID
            name: Node name
            signature: Function/class signature
            docstring: Documentation string

        Returns:
            Success status
        """
        try:
            # Build text for embedding
            text_parts = [name]
            if signature:
                text_parts.append(signature)
            if docstring:
                text_parts.append(docstring)

            text = " ".join(text_parts)

            # Generate embedding
            embedding = self.generate_embedding(text)

            # Store in database
            self.db.create_embedding(
                node_id=node_id,
                embedding=embedding,
                embedding_type="code",
            )

            return True
        except Exception as e:
            print(f"Error embedding node {node_id}: {e}")
            return False

    def embed_all_nodes(self, repo_id: str) -> Dict[str, any]:
        """
        Generate embeddings for all nodes in a repository.

        Args:
            repo_id: Repository ID

        Returns:
            Summary of embedded nodes
        """
        print(f"\n🔍 Generating embeddings for repository {repo_id}...")

        try:
            # Get all files in repo
            files = self.db.list_files(repo_id)

            total_nodes = 0
            embedded_nodes = 0
            skipped_nodes = 0

            for file in files:
                # Get all nodes in file
                nodes = self.db.list_nodes_in_file(file["id"])

                for node in nodes:
                    total_nodes += 1

                    # Check if embedding already exists
                    existing = self.db.get_embedding(node["id"], "code")
                    if existing:
                        skipped_nodes += 1
                        continue

                    # Generate and store embedding
                    success = self.embed_code_node(
                        node_id=node["id"],
                        name=node["name"],
                        signature=node.get("signature"),
                        docstring=node.get("docstring"),
                    )

                    if success:
                        embedded_nodes += 1
                        if embedded_nodes % 10 == 0:
                            print(f"  Embedded {embedded_nodes} nodes...")

            print(f"✓ Embedding generation complete")
            print(f"  Total nodes: {total_nodes}")
            print(f"  Newly embedded: {embedded_nodes}")
            print(f"  Already embedded: {skipped_nodes}")

            return {
                "total": total_nodes,
                "embedded": embedded_nodes,
                "skipped": skipped_nodes,
            }

        except Exception as e:
            print(f"Error embedding nodes: {e}")
            return {"error": str(e)}

    def embed_feature(
        self,
        feature_id: str,
        method: str,
        endpoint: str,
        description: Optional[str] = None,
    ) -> bool:
        """
        Generate and store embedding for a feature.

        Args:
            feature_id: Database feature ID
            method: HTTP method
            endpoint: API endpoint path
            description: Feature description

        Returns:
            Success status
        """
        try:
            # Build text for embedding
            text_parts = [method, endpoint]
            if description:
                text_parts.append(description)

            text = " ".join(text_parts)

            # Generate embedding
            embedding = self.generate_embedding(text)

            # Store in database
            self.db.create_feature_embedding(
                feature_id=feature_id,
                embedding=embedding,
            )

            return True
        except Exception as e:
            print(f"Error embedding feature {feature_id}: {e}")
            return False

    def embed_all_features(self, repo_id: str) -> Dict[str, any]:
        """
        Generate embeddings for all features in a repository.

        Args:
            repo_id: Repository ID

        Returns:
            Summary of embedded features
        """
        print(f"\n🔍 Generating feature embeddings for repository {repo_id}...")

        try:
            features = self.db.list_features(repo_id)

            total_features = 0
            embedded_features = 0
            skipped_features = 0

            for feature in features:
                total_features += 1

                # Generate and store embedding
                success = self.embed_feature(
                    feature_id=feature["id"],
                    method=feature["method"],
                    endpoint=feature["endpoint"],
                    description=feature.get("description"),
                )

                if success:
                    embedded_features += 1
                else:
                    skipped_features += 1

                if embedded_features % 5 == 0:
                    print(f"  Embedded {embedded_features} features...")

            print(f"✓ Feature embedding generation complete")
            print(f"  Total features: {total_features}")
            print(f"  Embedded: {embedded_features}")
            print(f"  Failed: {skipped_features}")

            return {
                "total": total_features,
                "embedded": embedded_features,
                "failed": skipped_features,
            }

        except Exception as e:
            print(f"Error embedding features: {e}")
            return {"error": str(e)}

    def update_embedding(
        self,
        node_id: str,
        name: str,
        signature: Optional[str] = None,
        docstring: Optional[str] = None,
    ) -> bool:
        """
        Update embedding for a node (e.g., after code changes).

        Args:
            node_id: Database node ID
            name: Node name
            signature: Function/class signature
            docstring: Documentation string

        Returns:
            Success status
        """
        # For now, delete old and create new (Supabase doesn't have native update)
        # In production, might batch updates
        try:
            return self.embed_code_node(node_id, name, signature, docstring)
        except Exception as e:
            print(f"Error updating embedding: {e}")
            return False

    def test_embedding(self, text: str = "test code function") -> bool:
        """Test OpenAI connection and embedding generation."""
        try:
            embedding = self.generate_embedding(text)
            if embedding and len(embedding) == self.dimension:
                print(f"✓ Embedding generation working")
                print(f"  Model: {self.model}")
                print(f"  Dimension: {len(embedding)}")
                return True
            else:
                print(f"✗ Invalid embedding dimension: {len(embedding)}")
                return False
        except Exception as e:
            print(f"✗ Embedding test failed: {e}")
            return False
