import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './NodeDetails.css';

interface Node {
  id: string;
  name: string;
  type: string;
  file_path: string;
  line_start: number;
  line_end: number;
}

interface NodeDetailsProps {
  node: Node;
}

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000/api';

const NodeDetails: React.FC<NodeDetailsProps> = ({ node }) => {
  const [callChain, setCallChain] = useState<string[]>([]);
  const [callers, setCallers] = useState<string[]>([]);
  const [incoming, setIncoming] = useState<any[]>([]);
  const [outgoing, setOutgoing] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (node.type === 'function') {
      loadFunctionDetails();
    } else {
      loadNodeEdges();
    }
  }, [node]);

  const loadFunctionDetails = async () => {
    try {
      setLoading(true);
      const [callsRes, callersRes] = await Promise.all([
        axios.post(`${API_BASE}/callchain`, { function_name: node.name }),
        axios.post(`${API_BASE}/callers`, { function_name: node.name }),
      ]);
      setCallChain(callsRes.data.calls || []);
      setCallers(callersRes.data.callers || []);
    } catch (err) {
      console.error('Failed to load function details:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadNodeEdges = async () => {
    try {
      setLoading(true);
      const [inRes, outRes] = await Promise.all([
        axios.get(`${API_BASE}/node/${node.id}/incoming`),
        axios.get(`${API_BASE}/node/${node.id}/outgoing`),
      ]);
      setIncoming(inRes.data.edges || []);
      setOutgoing(outRes.data.edges || []);
    } catch (err) {
      console.error('Failed to load node edges:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="node-details">
      <h3>{node.name}</h3>
      <div className="node-info">
        <p><strong>Type:</strong> {node.type}</p>
        <p><strong>File:</strong> {node.file_path}</p>
        <p><strong>Lines:</strong> {node.line_start}-{node.line_end}</p>
      </div>

      {loading ? (
        <div className="loading-small">Loading...</div>
      ) : (
        <>
          {node.type === 'function' && (
            <>
              <div className="details-section">
                <h4>Calls ({callChain.length})</h4>
                <ul>
                  {callChain.map((func, idx) => (
                    <li key={idx}>{func}</li>
                  ))}
                </ul>
                {callChain.length === 0 && <p className="empty">No calls</p>}
              </div>

              <div className="details-section">
                <h4>Called by ({callers.length})</h4>
                <ul>
                  {callers.map((func, idx) => (
                    <li key={idx}>{func}</li>
                  ))}
                </ul>
                {callers.length === 0 && <p className="empty">No callers</p>}
              </div>
            </>
          )}

          {node.type !== 'function' && (
            <>
              <div className="details-section">
                <h4>Incoming Edges ({incoming.length})</h4>
                <ul>
                  {incoming.map((edge, idx) => (
                    <li key={idx}>
                      <span className="edge-type">{edge.type}</span>
                    </li>
                  ))}
                </ul>
                {incoming.length === 0 && <p className="empty">None</p>}
              </div>

              <div className="details-section">
                <h4>Outgoing Edges ({outgoing.length})</h4>
                <ul>
                  {outgoing.map((edge, idx) => (
                    <li key={idx}>
                      <span className="edge-type">{edge.type}</span>
                    </li>
                  ))}
                </ul>
                {outgoing.length === 0 && <p className="empty">None</p>}
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
};

export default NodeDetails;
