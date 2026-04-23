# Phase 4: Semantic Layer for Code Indexing

## Overview

Phase 4 builds a persistent, queryable semantic layer on top of Codegraph. This enables intelligent feature discovery in large codebases (100k+ LOC, 500+ files).

### What You Get

- **Persistent Storage**: All code analysis stored in Supabase PostgreSQL
- **Semantic Search**: Find code by meaning, not just keywords
- **Feature Mapping**: Link API endpoints to implementation code
- **Impact Analysis**: See what code is affected by changes
- **Hybrid Search**: Combine keyword matching + vector similarity

### Architecture

```
FleetPanda Code
    ↓
Codegraph Parser (Phase 1-3)
├─ Extract functions, classes
├─ Build call graph
└─ Analyze data flows
    ↓
Supabase Database (Phase 4a)
├─ codegraph_nodes (functions, classes)
├─ codegraph_edges (calls, data flow)
├─ features (API endpoints)
└─ embeddings (semantic vectors)
    ↓
Semantic Layer (Phase 4b-4e)
├─ IndexGer: Populate database
├─ FeatureMapper: Find endpoints
├─ EmbeddingsGenerator: Vector search
└─ QueryEngine: Hybrid search
    ↓
APIs & UI (Phase 4f)
├─ /api/search/code
├─ /api/search/features
├─ Feature index view
└─ Impact analysis UI
```

## Components

### 1. Database Layer (`codegraph/db/`)

**Files:**
- `schema.sql` — PostgreSQL schema with 8 tables, pgvector, indexes, RLS
- `supabase_client.py` — Python client with CRUD methods
- `models.py` — Type-safe data models
- `migrations.py` — Schema management

**Key Tables:**
- `codegraph_repositories` — Projects being analyzed
- `codegraph_files` — Source files
- `codegraph_nodes` — Code elements (functions, classes)
- `codegraph_edges` — Relationships (calls, defines, uses)
- `features` — API endpoints (GET /api/dispatch)
- `feature_implementations` — Links features to code
- `embeddings` — Vector representations (1536-dim)
- `feature_embeddings` — Vector representations of endpoints

**Performance:**
- GIN index on node names (keyword search)
- IVFFlat index on embeddings (vector search)
- B-tree indexes on foreign keys
- Query latency: <500ms for large datasets

### 2. Feature Mapper (`codegraph/semantic/feature_mapper.py`)

Extract API endpoints from code:

```python
from codegraph.semantic import FeatureMapper

mapper = FeatureMapper()

# Find all endpoints in repository
features = mapper.map_features("/path/to/fleetpanda")
# Returns:
# [{method: 'POST', endpoint: '/api/dispatch', 
#   framework: 'express', line_number: 42, file: 'routes/dispatch.ts'}]
```

**Supports:**
- Express.js (`app.get('/path', handler)`)
- FastAPI (`@app.get('/path')`)
- Flask (`@app.route('/path')`)
- Fastify (`fastify.get('/path')`)
- Django (`path('route/', view)`)

**Features:**
- Auto-detect framework
- Infer service domain (dispatch, auth, payment)
- Generate descriptions from endpoint
- Find handler implementations

### 3. Codegraph Indexer (`codegraph/semantic/indexer.py`)

Populate Supabase with analysis:

```python
from codegraph.graph import GraphBuilder
from codegraph.db import SupabaseClient
from codegraph.semantic import CodegraphIndexer

# Build codegraph
builder = GraphBuilder()
graph = builder.analyze_directory("/path/to/fleetpanda")

# Index to Supabase
db = SupabaseClient()
indexer = CodegraphIndexer(db)
summary = indexer.index_repository(
    repo_name="fleetpanda",
    repo_path="/path/to/fleetpanda",
    graph=graph
)

# Result: {
#   'files': 450,
#   'nodes': 3200,
#   'edges': 12000,
#   'features': 85,
#   'implementations': 200
# }
```

**Workflow:**
1. Create/get repository
2. Index all files from graph
3. Index all nodes (functions, classes)
4. Index all edges (relationships)
5. Extract API features (endpoints)
6. Link features to implementations

### 4. Embeddings Generator (`codegraph/semantic/embeddings.py`)

Generate semantic embeddings using OpenAI:

```python
from codegraph.semantic import EmbeddingsGenerator

embeddings = EmbeddingsGenerator(db)

# Generate embeddings for all code
embeddings.embed_all_nodes(repo_id)
# Embedded 3200 nodes

# Generate embeddings for all features
embeddings.embed_all_features(repo_id)
# Embedded 85 features

# Test OpenAI connection
embeddings.test_embedding()
# ✓ Embedding generation working
```

**Features:**
- OpenAI text-embedding-3-small model
- 1536-dimensional embeddings
- Combine name + signature + docstring
- Automatic caching (skip existing)
- Error handling with fallback

### 5. Query Engine (`codegraph/semantic/query_engine.py`)

Hybrid search and analysis:

```python
from codegraph.semantic import QueryEngine

engine = QueryEngine(db)

# Search by keyword
results = engine.search_code_by_keyword(
    repo_id, "authenticate", limit=10
)

# Search by semantics (requires embedding)
results = engine.search_code_by_semantics(
    repo_id, query_embedding, limit=10
)

# Hybrid search
results = engine.hybrid_search(
    repo_id, "user authentication", query_embedding
)

# Find what calls a function
impacts = engine.find_impact(node_id, max_depth=3)

# Feature analysis
analysis = engine.analyze_feature(feature_id)
```

## Usage Example

### Complete Workflow

```python
from pathlib import Path
from codegraph.graph import GraphBuilder
from codegraph.db import SupabaseClient
from codegraph.semantic import (
    CodegraphIndexer,
    EmbeddingsGenerator,
    QueryEngine,
)

# 1. Analyze repository
print("Analyzing repository...")
builder = GraphBuilder()
graph = builder.analyze_directory("/path/to/fleetpanda")

# 2. Index to Supabase
print("Indexing to Supabase...")
db = SupabaseClient()
indexer = CodegraphIndexer(db)
summary = indexer.index_repository(
    repo_name="fleetpanda",
    repo_path="/path/to/fleetpanda",
    graph=graph
)

# 3. Generate embeddings
print("Generating embeddings...")
embeddings = EmbeddingsGenerator(db)
embeddings.embed_all_nodes(summary["repository_id"])
embeddings.embed_all_features(summary["repository_id"])

# 4. Query the index
print("Querying index...")
engine = QueryEngine(db)

# Find dispatch endpoints
features = engine.search_features(summary["repository_id"], "dispatch")
for feature in features:
    print(f"{feature['method']} {feature['endpoint']}")
    
    # Get implementation
    impls = engine.get_feature_implementation(feature["id"])
    print(f"  Implemented by: {impls[0]['node_id']}")
    
    # Analyze impact
    analysis = engine.analyze_feature(feature["id"])
    print(f"  Affected nodes: {len(analysis['impact_analysis'])}")
```

## Data Flow

### Indexing Flow

```
Repository Code
    ↓ (Codegraph Parser)
Graph: nodes, edges
    ↓ (CodegraphIndexer)
Supabase:
  ├─ files table
  ├─ nodes table
  ├─ edges table (call graph)
  └─ features table (API endpoints)
    ↓ (FeatureMapper)
Link features to implementation nodes
    ↓ (EmbeddingsGenerator)
Generate vectors for:
  ├─ Code nodes (1536-dim)
  └─ Features (1536-dim)
    ↓
Complete Index Ready
```

### Query Flow

```
User Query: "Find auth code"
    ↓
QueryEngine.hybrid_search():
  ├─ Keyword search: "auth*" → 50 matches
  ├─ Semantic search: embedding→similar vectors → 30 matches
  └─ Combine & rank → Top 10 results
    ↓
Results:
  ├─ authenticate() function
  ├─ AuthService class
  ├─ isAuthenticated() middleware
  └─ ...
```

## Performance Characteristics

### Storage
- ~100 bytes per node (metadata)
- ~50 bytes per edge
- ~6KB per embedding (1536 × 4 bytes)
- Example: 3200 nodes + 85 features = ~25MB

### Query Performance (with indexes)
- Keyword search: <100ms
- Vector search: <300ms
- Hybrid search: <500ms

### Generation
- Embedding generation: ~0.5s per node (with OpenAI API)
- Full repository: 3-5 minutes for 3000 nodes

## Configuration

### Environment Variables

```bash
# Supabase
SUPABASE_URL=https://project.supabase.co
SUPABASE_KEY=service-role-key

# OpenAI
OPENAI_API_KEY=sk-...

# Optional
CODEGRAPH_EMBEDDING_MODEL=text-embedding-3-small
CODEGRAPH_EMBEDDING_BATCH_SIZE=20
```

### Client Configuration

```python
from codegraph.semantic import EmbeddingsGenerator

embeddings = EmbeddingsGenerator(
    db_client,
    api_key="custom-key"  # Overrides env var
)

# Custom model (must be OpenAI compatible)
embeddings.model = "text-embedding-3-large"  # 3072-dim
```

## Limitations & Future Work

### Current Limitations
1. Feature mapper detects endpoints from route definitions only
2. Simple handler linking (name matching heuristic)
3. Vector search requires pre-generated embeddings
4. No incremental updates (full re-index needed)

### Phase 4f (Future)
1. API endpoints for semantic search
2. React UI for feature index
3. Impact analysis visualization
4. Export to documentation

## Troubleshooting

### Embeddings not generated
- Check `OPENAI_API_KEY` environment variable
- Verify nodes exist in database
- Check Supabase connection: `db.test_connection()`

### Vector search returns no results
- Ensure embeddings table is populated
- Check embedding dimension (should be 1536)
- Lower `match_threshold` (try 0.3)

### Slow queries
- Verify indexes exist: `\d codegraph_nodes`
- Check query plan: `EXPLAIN ANALYZE SELECT...`
- Consider larger `work_mem` setting for IVFFlat

### Import errors
```bash
# Install dependencies
pip install -r requirements.txt
# Or individually:
pip install supabase openai python-dotenv
```

## Next: Phase 4f

See [PLAN.md](./PLAN.md) for Phase 4f API & UI integration:
- Add FastAPI endpoints for semantic search
- Create Feature Index React component
- Implement impact analysis visualization
