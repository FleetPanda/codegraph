import React, { useEffect, useRef } from 'react';
import cytoscape from 'cytoscape';
import './GraphViewer.css';

interface Node {
  id: string;
  name: string;
  type: string;
  file_path: string;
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

interface GraphViewerProps {
  graphData: GraphData;
  selectedNode: Node | null;
  onSelectNode: (nodeId: string) => void;
}

const GraphViewer: React.FC<GraphViewerProps> = ({
  graphData,
  selectedNode,
  onSelectNode,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<any>(null);

  useEffect(() => {
    if (!containerRef.current || graphData.nodes.length === 0) return;

    const elements = [
      ...graphData.nodes.map(node => ({
        data: {
          id: node.id,
          label: node.name,
          type: node.type,
        },
      })),
      ...graphData.edges.map((edge, idx) => ({
        data: {
          id: `${edge.source}-${edge.target}-${idx}`,
          source: edge.source,
          target: edge.target,
          type: edge.type,
        },
      })),
    ];

    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: [
        {
          selector: 'node',
          style: {
            'content': 'data(label)',
            'text-valign': 'center',
            'text-halign': 'center',
            'background-color': '#4CAF50',
            'color': '#fff',
            'font-size': 12,
            'padding': 5,
            'width': 80,
            'height': 40,
            'border-width': 2,
            'border-color': '#2E7D32',
          },
        },
        {
          selector: 'node[type="file"]',
          style: {
            'background-color': '#2196F3',
            'border-color': '#1565C0',
          },
        },
        {
          selector: 'node[type="class"]',
          style: {
            'background-color': '#FF9800',
            'border-color': '#E65100',
          },
        },
        {
          selector: 'node:selected',
          style: {
            'background-color': '#FFC107',
            'color': '#000',
            'border-width': 3,
          },
        },
        {
          selector: 'edge',
          style: {
            'target-arrow-shape': 'triangle',
            'line-color': '#999',
            'target-arrow-color': '#999',
            'width': 2,
            'curve-style': 'bezier',
            'label': 'data(type)',
            'font-size': 10,
            'text-background-color': '#fff',
            'text-background-opacity': 0.8,
            'text-background-padding': 2,
          },
        },
        {
          selector: 'edge[type="calls"]',
          style: {
            'line-color': '#FF5252',
            'target-arrow-color': '#FF5252',
          },
        },
        {
          selector: 'edge[type="defines"]',
          style: {
            'line-color': '#2196F3',
            'target-arrow-color': '#2196F3',
          },
        },
        {
          selector: 'edge[type="imports"]',
          style: {
            'line-color': '#9C27B0',
            'target-arrow-color': '#9C27B0',
          },
        },
      ],
      layout: {
        name: 'cose',
        directed: true,
        animate: true,
        animationDuration: 500,
      },
    });

    cy.on('tap', 'node', function (e: any) {
      const node = e.target;
      cy.elements('node').style('background-color', function (el: any) {
        if (el.id() === node.id()) {
          return '#FFC107';
        }
        return el.data('type') === 'file' ? '#2196F3' :
               el.data('type') === 'class' ? '#FF9800' : '#4CAF50';
      });
      onSelectNode(node.id());
    });

    cyRef.current = cy;

    return () => {
      cy.destroy();
    };
  }, [graphData, onSelectNode]);

  return (
    <div className="graph-viewer">
      <div className="graph-container" ref={containerRef} />
      <div className="graph-legend">
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#4CAF50' }}></span>
          Function
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#2196F3' }}></span>
          File
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#FF9800' }}></span>
          Class
        </div>
      </div>
    </div>
  );
};

export default GraphViewer;
