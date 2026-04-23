import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './FeatureIndex.css';

interface Feature {
  id: string;
  method: string;
  endpoint: string;
  description?: string;
  service?: string;
}

interface FeatureIndexProps {
  onFeatureSelect?: (feature: Feature) => void;
}

export default function FeatureIndex({ onFeatureSelect }: FeatureIndexProps) {
  const [features, setFeatures] = useState<Feature[]>([]);
  const [filteredFeatures, setFilteredFeatures] = useState<Feature[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filterService, setFilterService] = useState<string>('');
  const [filterMethod, setFilterMethod] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');

  const services = Array.from(new Set(features.map(f => f.service).filter(Boolean)));
  const methods = Array.from(new Set(features.map(f => f.method)));

  useEffect(() => {
    loadFeatures();
  }, []);

  useEffect(() => {
    filterFeatures();
  }, [features, filterService, filterMethod, searchQuery]);

  const loadFeatures = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await axios.post('/api/semantic/features', {
        query: '',
        limit: 100,
      });

      setFeatures(response.data.features || []);
    } catch (err: any) {
      setError('Failed to load features');
      setFeatures([]);
    } finally {
      setLoading(false);
    }
  };

  const filterFeatures = () => {
    let result = features;

    if (filterService) {
      result = result.filter(f => f.service === filterService);
    }

    if (filterMethod) {
      result = result.filter(f => f.method === filterMethod);
    }

    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      result = result.filter(
        f =>
          f.endpoint.toLowerCase().includes(q) ||
          (f.description && f.description.toLowerCase().includes(q))
      );
    }

    setFilteredFeatures(result);
  };

  const getMethodColor = (method: string) => {
    const colors: Record<string, string> = {
      GET: '#61affe',
      POST: '#49cc90',
      PUT: '#fca130',
      PATCH: '#50e3c2',
      DELETE: '#f93e3e',
      HEAD: '#9012fe',
      OPTIONS: '#0ed321',
    };
    return colors[method] || '#999';
  };

  const handleFeatureClick = (feature: Feature) => {
    if (onFeatureSelect) {
      onFeatureSelect(feature);
    }
  };

  if (loading) {
    return (
      <div className="feature-index">
        <div className="loading">Loading API features...</div>
      </div>
    );
  }

  return (
    <div className="feature-index">
      <div className="feature-header">
        <h2>API Feature Index</h2>
        <div className="feature-count">{filteredFeatures.length} endpoints</div>
      </div>

      <div className="feature-filters">
        <input
          type="text"
          placeholder="Search endpoints..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="filter-input"
        />

        <select
          value={filterMethod}
          onChange={(e) => setFilterMethod(e.target.value)}
          className="filter-select"
        >
          <option value="">All Methods</option>
          {methods.map(method => (
            <option key={method} value={method}>{method}</option>
          ))}
        </select>

        <select
          value={filterService}
          onChange={(e) => setFilterService(e.target.value)}
          className="filter-select"
        >
          <option value="">All Services</option>
          {services.map(service => (
            <option key={service} value={service}>{service}</option>
          ))}
        </select>

        {(filterMethod || filterService || searchQuery) && (
          <button
            onClick={() => {
              setFilterMethod('');
              setFilterService('');
              setSearchQuery('');
            }}
            className="clear-filters"
          >
            Clear Filters
          </button>
        )}
      </div>

      {error && <div className="error-message">{error}</div>}

      {filteredFeatures.length === 0 && !loading && (
        <div className="no-features">
          {features.length === 0
            ? 'No API features found'
            : 'No features match the selected filters'}
        </div>
      )}

      {filteredFeatures.length > 0 && (
        <div className="features-table">
          <div className="table-header">
            <div className="col-method">Method</div>
            <div className="col-endpoint">Endpoint</div>
            <div className="col-description">Description</div>
            <div className="col-service">Service</div>
          </div>

          {filteredFeatures.map(feature => (
            <div
              key={feature.id}
              className="table-row"
              onClick={() => handleFeatureClick(feature)}
            >
              <div className="col-method">
                <span
                  className="method-badge"
                  style={{ backgroundColor: getMethodColor(feature.method) }}
                >
                  {feature.method}
                </span>
              </div>
              <div className="col-endpoint">
                <code>{feature.endpoint}</code>
              </div>
              <div className="col-description">
                {feature.description || '—'}
              </div>
              <div className="col-service">
                {feature.service && (
                  <span className="service-tag">{feature.service}</span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
