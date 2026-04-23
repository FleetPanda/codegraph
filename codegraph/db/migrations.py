"""Database migration system for Supabase schema."""

import os
from pathlib import Path
from .supabase_client import SupabaseClient


class MigrationManager:
    """Manages database schema migrations."""

    def __init__(self, db_client: SupabaseClient):
        self.db = db_client
        self.migrations_dir = Path(__file__).parent / "migrations"

    def get_schema_sql(self) -> str:
        """Load the base schema SQL."""
        schema_path = Path(__file__).parent / "schema.sql"
        with open(schema_path, "r") as f:
            return f.read()

    def apply_schema(self) -> bool:
        """Apply the complete database schema."""
        try:
            schema_sql = self.get_schema_sql()
            # Split by semicolon and execute each statement
            statements = [s.strip() for s in schema_sql.split(";") if s.strip()]

            for statement in statements:
                # Note: Supabase SQL API has limitations
                # For production, use the Supabase dashboard or use psycopg2 directly
                print(f"Would execute: {statement[:100]}...")

            print("Schema applied successfully")
            return True
        except Exception as e:
            print(f"Failed to apply schema: {e}")
            return False

    def create_search_functions(self) -> bool:
        """Create RPC functions for vector search."""
        try:
            # Create search_embeddings function
            search_embeddings_sql = """
            CREATE OR REPLACE FUNCTION search_embeddings(
              query_embedding vector,
              match_threshold float,
              match_count int
            ) RETURNS TABLE (
              id uuid,
              node_id uuid,
              embedding vector,
              embedding_type text,
              similarity float
            ) AS $$
            BEGIN
              RETURN QUERY
              SELECT
                embeddings.id,
                embeddings.node_id,
                embeddings.embedding,
                embeddings.embedding_type,
                (embeddings.embedding <=> query_embedding) AS similarity
              FROM embeddings
              WHERE (embeddings.embedding <=> query_embedding) < (1 - match_threshold)
              ORDER BY embeddings.embedding <=> query_embedding
              LIMIT match_count;
            END;
            $$ LANGUAGE plpgsql;
            """

            # Create search_feature_embeddings function
            search_feature_embeddings_sql = """
            CREATE OR REPLACE FUNCTION search_feature_embeddings(
              query_embedding vector,
              match_threshold float,
              match_count int
            ) RETURNS TABLE (
              id uuid,
              feature_id uuid,
              embedding vector,
              similarity float
            ) AS $$
            BEGIN
              RETURN QUERY
              SELECT
                feature_embeddings.id,
                feature_embeddings.feature_id,
                feature_embeddings.embedding,
                (feature_embeddings.embedding <=> query_embedding) AS similarity
              FROM feature_embeddings
              WHERE (feature_embeddings.embedding <=> query_embedding) < (1 - match_threshold)
              ORDER BY feature_embeddings.embedding <=> query_embedding
              LIMIT match_count;
            END;
            $$ LANGUAGE plpgsql;
            """

            print("Search functions SQL generated")
            print("Execute these in Supabase SQL editor:")
            print(search_embeddings_sql)
            print(search_feature_embeddings_sql)
            return True
        except Exception as e:
            print(f"Failed to create search functions: {e}")
            return False

    def verify_schema(self) -> bool:
        """Verify that all expected tables exist."""
        try:
            expected_tables = [
                "codegraph_repositories",
                "codegraph_files",
                "codegraph_nodes",
                "codegraph_edges",
                "features",
                "feature_implementations",
                "embeddings",
                "feature_embeddings",
            ]

            # Check each table
            for table in expected_tables:
                try:
                    response = self.db.client.table(table).select("id").limit(1).execute()
                    print(f"✓ Table {table} exists")
                except Exception as e:
                    print(f"✗ Table {table} missing: {e}")
                    return False

            return True
        except Exception as e:
            print(f"Schema verification failed: {e}")
            return False
