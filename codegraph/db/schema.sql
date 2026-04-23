-- Codegraph Supabase Schema
-- Enable pgvector extension for vector embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- Repositories
CREATE TABLE IF NOT EXISTS codegraph_repositories (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  url TEXT,
  language TEXT,
  analyzed_at TIMESTAMP WITH TIME ZONE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Files
CREATE TABLE IF NOT EXISTS codegraph_files (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  repo_id UUID NOT NULL REFERENCES codegraph_repositories(id) ON DELETE CASCADE,
  file_path TEXT NOT NULL,
  language TEXT,
  content_hash TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  UNIQUE(repo_id, file_path)
);

-- Nodes (functions, classes, variables, etc)
CREATE TABLE IF NOT EXISTS codegraph_nodes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  file_id UUID NOT NULL REFERENCES codegraph_files(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  type TEXT NOT NULL, -- 'function', 'class', 'variable', 'import'
  line_start INT,
  line_end INT,
  signature TEXT,
  docstring TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Edges (relationships between nodes)
CREATE TABLE IF NOT EXISTS codegraph_edges (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_id UUID NOT NULL REFERENCES codegraph_nodes(id) ON DELETE CASCADE,
  target_id UUID NOT NULL REFERENCES codegraph_nodes(id) ON DELETE CASCADE,
  edge_type TEXT NOT NULL, -- 'calls', 'defines', 'uses', 'imports', 'data_flow', 'returns'
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  UNIQUE(source_id, target_id, edge_type)
);

-- Features (API endpoints)
CREATE TABLE IF NOT EXISTS features (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  repo_id UUID NOT NULL REFERENCES codegraph_repositories(id) ON DELETE CASCADE,
  method TEXT NOT NULL, -- GET, POST, PUT, DELETE, PATCH
  endpoint TEXT NOT NULL, -- /api/dispatch
  description TEXT,
  service TEXT, -- dispatcher, auth, payment, etc
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  UNIQUE(repo_id, method, endpoint)
);

-- Feature implementations (maps features to code nodes)
CREATE TABLE IF NOT EXISTS feature_implementations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  feature_id UUID NOT NULL REFERENCES features(id) ON DELETE CASCADE,
  node_id UUID NOT NULL REFERENCES codegraph_nodes(id) ON DELETE CASCADE,
  implementation_type TEXT, -- 'handler', 'validator', 'service', 'model'
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  UNIQUE(feature_id, node_id)
);

-- Embeddings (code embeddings for semantic search)
CREATE TABLE IF NOT EXISTS embeddings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  node_id UUID NOT NULL REFERENCES codegraph_nodes(id) ON DELETE CASCADE,
  embedding vector(1536), -- OpenAI embedding dimension
  embedding_type TEXT, -- 'code', 'docstring', 'signature'
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  UNIQUE(node_id, embedding_type)
);

-- Feature embeddings (for semantic feature search)
CREATE TABLE IF NOT EXISTS feature_embeddings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  feature_id UUID NOT NULL REFERENCES features(id) ON DELETE CASCADE,
  embedding vector(1536),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  UNIQUE(feature_id)
);

-- Indexes for performance

-- Keyword search on nodes
CREATE INDEX IF NOT EXISTS idx_nodes_name_gin ON codegraph_nodes USING GIN (to_tsvector('english', name));
CREATE INDEX IF NOT EXISTS idx_nodes_type ON codegraph_nodes(type);
CREATE INDEX IF NOT EXISTS idx_nodes_file_id ON codegraph_nodes(file_id);

-- Vector search on embeddings
CREATE INDEX IF NOT EXISTS idx_embeddings_vector ON embeddings USING ivfflat (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_embeddings_node_id ON embeddings(node_id);

-- Feature lookup
CREATE INDEX IF NOT EXISTS idx_features_endpoint ON features(method, endpoint);
CREATE INDEX IF NOT EXISTS idx_features_service ON features(service);
CREATE INDEX IF NOT EXISTS idx_features_repo_id ON features(repo_id);

-- Feature embeddings search
CREATE INDEX IF NOT EXISTS idx_feature_embeddings_vector ON feature_embeddings USING ivfflat (embedding vector_cosine_ops);

-- Call graph optimization
CREATE INDEX IF NOT EXISTS idx_edges_source ON codegraph_edges(source_id);
CREATE INDEX IF NOT EXISTS idx_edges_target ON codegraph_edges(target_id);
CREATE INDEX IF NOT EXISTS idx_edges_type ON codegraph_edges(edge_type);

-- File search
CREATE INDEX IF NOT EXISTS idx_files_repo_path ON codegraph_files(repo_id, file_path);

-- Row Level Security policies
ALTER TABLE codegraph_repositories ENABLE ROW LEVEL SECURITY;
ALTER TABLE codegraph_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE codegraph_nodes ENABLE ROW LEVEL SECURITY;
ALTER TABLE codegraph_edges ENABLE ROW LEVEL SECURITY;
ALTER TABLE features ENABLE ROW LEVEL SECURITY;
ALTER TABLE feature_implementations ENABLE ROW LEVEL SECURITY;
ALTER TABLE embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE feature_embeddings ENABLE ROW LEVEL SECURITY;

-- RLS Policies - Allow all for now (can be refined by auth user)
CREATE POLICY "Allow all access" ON codegraph_repositories FOR ALL USING (true);
CREATE POLICY "Allow all access" ON codegraph_files FOR ALL USING (true);
CREATE POLICY "Allow all access" ON codegraph_nodes FOR ALL USING (true);
CREATE POLICY "Allow all access" ON codegraph_edges FOR ALL USING (true);
CREATE POLICY "Allow all access" ON features FOR ALL USING (true);
CREATE POLICY "Allow all access" ON feature_implementations FOR ALL USING (true);
CREATE POLICY "Allow all access" ON embeddings FOR ALL USING (true);
CREATE POLICY "Allow all access" ON feature_embeddings FOR ALL USING (true);
