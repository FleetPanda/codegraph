import React, { useState } from 'react';
import axios from 'axios';
import './SemanticSearch.css';

interface SearchResult {
  id: string;
  name: string;
  type: string;
  file_path?: string;
  line_start?: number;
}

interface SemanticSearchProps {
  onResultSelect?: (result: SearchResult) => void;
}

export default function SemanticSearch({ onResultSelect }: SemanticSearchProps) {
  const [query, setQuery] = useState('');
  const [searchType, setSearchType] = useState<'hybrid' | 'keyword' | 'semantic'>('hybrid');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const endpoint = `/api/semantic/search/${searchType}`;
      const response = await axios.post(endpoint, {
        query,
        limit: 15,
      });

      setResults(response.data.results || []);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Search failed');
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  const handleResultClick = (result: SearchResult) => {
    if (onResultSelect) {
      onResultSelect(result);
    }
  };

  return (
    <div className="semantic-search">
      <h2>Semantic Code Search</h2>

      <form onSubmit={handleSearch} className="search-form">
        <div className="search-input-group">
          <input
            type="text"
            placeholder="Search code by keyword or description..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="search-input"
          />
          <button type="submit" disabled={loading} className="search-button">
            {loading ? 'Searching...' : 'Search'}
          </button>
        </div>

        <div className="search-options">
          <label>
            <input
              type="radio"
              value="hybrid"
              checked={searchType === 'hybrid'}
              onChange={(e) => setSearchType(e.target.value as any)}
            />
            Hybrid (Keyword + Semantic)
          </label>
          <label>
            <input
              type="radio"
              value="keyword"
              checked={searchType === 'keyword'}
              onChange={(e) => setSearchType(e.target.value as any)}
            />
            Keyword Only
          </label>
          <label>
            <input
              type="radio"
              value="semantic"
              checked={searchType === 'semantic'}
              onChange={(e) => setSearchType(e.target.value as any)}
            />
            Semantic Only
          </label>
        </div>
      </form>

      {error && <div className="error-message">{error}</div>}

      {results.length > 0 && (
        <div className="search-results">
          <h3>Results ({results.length})</h3>
          <div className="results-list">
            {results.map((result) => (
              <div
                key={result.id}
                className="result-item"
                onClick={() => handleResultClick(result)}
              >
                <div className="result-name">
                  <span className="result-type">{result.type}</span>
                  <span className="result-title">{result.name}</span>
                </div>
                {result.file_path && (
                  <div className="result-location">
                    <span className="file-path">{result.file_path}</span>
                    {result.line_start && (
                      <span className="line-number">Line {result.line_start}</span>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {!loading && results.length === 0 && query && !error && (
        <div className="no-results">No results found for "{query}"</div>
      )}
    </div>
  );
}
