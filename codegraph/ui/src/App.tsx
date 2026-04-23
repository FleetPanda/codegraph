import React, { useState, useEffect } from 'react';
import axios from 'axios';
import GraphViewer from './components/GraphViewer';
import SearchBar from './components/SearchBar';
import NodeDetails from './components/NodeDetails';
import './App.css';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000/api';

interface Node {
  id: string;
  name: string;
  type: string;
  file_path: string;
  line_start: number;
  line_end: number;
}

interface Edge {
  source: string;
  target: string;
  type: string;
}

interface GraphData {
  nodes: Node[];
  edges: Edge[];
}

function App() {
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], edges: [] });
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchResults, setSearchResults] = useState<Node[]>([]);

  useEffect(() => {
    loadGraph();
  }, []);

  const loadGraph = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_BASE}/graph`);
      setGraphData(response.data);
      setError(null);
    } catch (err) {
      setError('Failed to load graph');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async (query: string) => {
    try {
      const response = await axios.post(`${API_BASE}/search`, {
        query: query,
      });
      setSearchResults(response.data.results);
    } catch (err) {
      console.error('Search failed:', err);
    }
  };

  const handleSelectNode = (nodeId: string) => {
    const node = graphData.nodes.find(n => n.id === nodeId);
    if (node) {
      setSelectedNode(node);
    }
  };

  const handleSelectSearchResult = (node: Node) => {
    setSelectedNode(node);
    setSearchResults([]);
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>🕸️ Codegraph</h1>
        <p>Interactive Code Dependency Analysis</p>
      </header>

      <div className="App-container">
        <div className="sidebar">
          <SearchBar onSearch={handleSearch} />

          {searchResults.length > 0 && (
            <div className="search-results">
              <h3>Search Results ({searchResults.length})</h3>
              <ul>
                {searchResults.map(node => (
                  <li key={node.id} onClick={() => handleSelectSearchResult(node)}>
                    <span className="node-type">{node.type}</span>
                    {node.name}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {selectedNode && (
            <NodeDetails node={selectedNode} />
          )}
        </div>

        <div className="graph-container">
          {loading && <div className="loading">Loading graph...</div>}
          {error && <div className="error">{error}</div>}
          {!loading && graphData.nodes.length > 0 && (
            <GraphViewer
              graphData={graphData}
              selectedNode={selectedNode}
              onSelectNode={handleSelectNode}
            />
          )}
          {!loading && graphData.nodes.length === 0 && (
            <div className="no-data">No data available. Run codegraph analyze first.</div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
