import React, { useState, useEffect } from 'react';
import axios from 'axios';
import GraphViewer from './components/GraphViewer.js';
import SearchBar from './components/SearchBar.tsx';
import NodeDetails from './components/NodeDetails.tsx';
import SemanticSearch from './components/SemanticSearch.tsx';
import FeatureIndex from './components/FeatureIndex.tsx';
import './App.css';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000/api';

function App() {
  const [activeTab, setActiveTab] = useState('graph');
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [selectedNode, setSelectedNode] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchResults, setSearchResults] = useState([]);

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

  const handleSearch = async (query) => {
    try {
      const response = await axios.post(`${API_BASE}/search`, {
        query: query,
      });
      setSearchResults(response.data.results);
    } catch (err) {
      console.error('Search failed:', err);
    }
  };

  const handleSelectNode = (nodeId) => {
    const node = graphData.nodes.find(n => n.id === nodeId);
    if (node) {
      setSelectedNode(node);
    }
  };

  const handleSelectSearchResult = (node) => {
    setSelectedNode(node);
    setSearchResults([]);
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>🕸️ Codegraph</h1>
        <p>Interactive Code Dependency Analysis with Semantic Search</p>
      </header>

      <nav className="app-tabs">
        <button
          className={`tab-button ${activeTab === 'graph' ? 'active' : ''}`}
          onClick={() => setActiveTab('graph')}
        >
          📊 Code Graph
        </button>
        <button
          className={`tab-button ${activeTab === 'semantic' ? 'active' : ''}`}
          onClick={() => setActiveTab('semantic')}
        >
          🔍 Semantic Search
        </button>
        <button
          className={`tab-button ${activeTab === 'features' ? 'active' : ''}`}
          onClick={() => setActiveTab('features')}
        >
          🎯 API Features
        </button>
      </nav>

      <div className="App-container">
        {activeTab === 'graph' && (
          <>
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
          </>
        )}

        {activeTab === 'semantic' && (
          <div className="tab-content">
            <SemanticSearch onResultSelect={(result) => {
              setSelectedNode({
                id: result.id,
                name: result.name,
                type: result.type,
                file_path: result.file_path || '',
                line_start: result.line_start || 0,
                line_end: 0,
              });
            }} />
          </div>
        )}

        {activeTab === 'features' && (
          <div className="tab-content">
            <FeatureIndex onFeatureSelect={(feature) => {
              console.log('Selected feature:', feature);
            }} />
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
