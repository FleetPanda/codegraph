# Supabase Setup Guide for Codegraph

This guide walks through setting up Supabase for the Codegraph semantic layer.

## Prerequisites

- Supabase account (free tier available at https://supabase.com)
- Python 3.8+
- `supabase-py` library

## Step 1: Create Supabase Project

1. Go to https://supabase.com and sign up/log in
2. Click "New Project"
3. Select your organization and enter:
   - **Name**: codegraph (or your preferred name)
   - **Database Password**: Create a strong password
   - **Region**: Choose closest to your location
4. Click "Create new project" and wait for initialization (5-10 minutes)

## Step 2: Enable pgvector Extension

1. In Supabase dashboard, go to **SQL Editor** (left sidebar)
2. Click **New Query**
3. Paste and run:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
4. Click **Run**

## Step 3: Create Database Schema

1. In **SQL Editor**, click **New Query**
2. Copy the entire contents of `codegraph/db/schema.sql`
3. Paste into the query editor
4. Click **Run**

Verify tables were created by going to **Table Editor** and confirming these tables exist:
- `codegraph_repositories`
- `codegraph_files`
- `codegraph_nodes`
- `codegraph_edges`
- `features`
- `feature_implementations`
- `embeddings`
- `feature_embeddings`

## Step 4: Create Search Functions

1. In **SQL Editor**, click **New Query**
2. Paste the following code:

```sql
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
```

3. Click **Run**
4. Create another query for feature embeddings:

```sql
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
```

5. Click **Run**

## Step 5: Get Connection Credentials

1. Go to **Settings** > **API** (left sidebar)
2. Copy and save:
   - **Project URL** (under "Project URL")
   - **Service Role Secret** (under "Project API keys" - this is your API key)

## Step 6: Set Environment Variables

Create a `.env` file in the project root:

```bash
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-service-role-key-here
OPENAI_API_KEY=your-openai-api-key-here
```

Or set environment variables in your shell:

```bash
export SUPABASE_URL="https://your-project-id.supabase.co"
export SUPABASE_KEY="your-service-role-key-here"
export OPENAI_API_KEY="your-openai-api-key-here"
```

## Step 7: Install Dependencies

```bash
pip install supabase python-dotenv openai
```

## Step 8: Test Connection

```python
from codegraph.db import SupabaseClient

client = SupabaseClient()
if client.test_connection():
    print("✓ Successfully connected to Supabase!")
else:
    print("✗ Connection failed")
```

## Row Level Security (RLS)

The schema enables RLS with permissive policies for development. For production:

1. Go to **Authentication** > **Policies**
2. Modify policies to restrict access:
   - Only allow authenticated users
   - Scope access by user_id or organization
   - Implement proper authorization checks

## Performance Tuning

Indexes are already created in the schema:
- **GIN index** on node names for keyword search
- **IVFFlat indexes** on embedding vectors for semantic search
- **B-tree indexes** on foreign keys and frequently filtered columns

Monitor performance in **Database** > **Query Performance**.

## Backup

1. Go to **Database** > **Backups**
2. Enable automated backups (7-day retention on free tier)
3. Download manual backup before major changes:
   - **Backups** > **Download**

## Troubleshooting

### "Extension pgvector not available"
- pgvector must be enabled (Step 2) before creating embedding tables
- Re-run the CREATE EXTENSION command

### "Service role key not found"
- Use **Service Role Secret** not **anon public key**
- Keys are under **Settings** > **API** > **Project API keys**

### Connection timeout
- Verify SUPABASE_URL is correct format: `https://xxxxx.supabase.co`
- Check internet connectivity
- Verify API key has not expired (reset in Settings if needed)

### Vector search returns no results
- Ensure embeddings were created (check embeddings table in Table Editor)
- Verify query embedding dimension matches (should be 1536 for OpenAI)
- Lower match_threshold value (try 0.3 instead of 0.5)

## Next Steps

1. **Phase 4b**: Build indexer to populate database from code
2. **Phase 4c**: Generate embeddings using OpenAI API
3. **Phase 4d**: Implement semantic search endpoint
4. **Phase 4e**: Create Feature Registry for FleetPanda

See PLAN.md for detailed implementation roadmap.
