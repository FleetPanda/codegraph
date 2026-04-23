"""Core graph model for code analysis."""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class NodeType(str, Enum):
    """Types of nodes in the code graph."""
    FILE = "file"
    CLASS = "class"
    FUNCTION = "function"
    VARIABLE = "variable"
    IMPORT = "import"


class EdgeType(str, Enum):
    """Types of edges in the code graph."""
    CALLS = "calls"
    DEFINES = "defines"
    USES = "uses"
    IMPORTS = "imports"
    DATA_FLOW = "data_flow"
    RETURNS = "returns"


@dataclass
class Node:
    """Represents a code element (file, class, function, variable)."""

    id: str  # Unique identifier
    name: str  # Human-readable name
    type: NodeType  # Type of node
    file_path: str  # Path to the file
    line_start: int  # Start line number
    line_end: int  # End line number
    language: str  # Programming language
    metadata: dict = field(default_factory=dict)  # Additional metadata

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, Node):
            return False
        return self.id == other.id


@dataclass
class Edge:
    """Represents a relationship between nodes."""

    source_id: str  # ID of source node
    target_id: str  # ID of target node
    type: EdgeType  # Type of relationship
    metadata: dict = field(default_factory=dict)  # Additional metadata

    def __hash__(self):
        return hash((self.source_id, self.target_id, self.type))

    def __eq__(self, other):
        if not isinstance(other, Edge):
            return False
        return (self.source_id == other.source_id and
                self.target_id == other.target_id and
                self.type == other.type)


class Graph:
    """In-memory code dependency graph."""

    def __init__(self):
        self.nodes: dict[str, Node] = {}
        self.edges: set[Edge] = set()

    def add_node(self, node: Node) -> None:
        """Add a node to the graph."""
        self.nodes[node.id] = node

    def add_edge(self, edge: Edge) -> None:
        """Add an edge to the graph."""
        self.edges.add(edge)

    def get_node(self, node_id: str) -> Optional[Node]:
        """Get a node by ID."""
        return self.nodes.get(node_id)

    def get_nodes_by_type(self, node_type: NodeType) -> list[Node]:
        """Get all nodes of a specific type."""
        return [n for n in self.nodes.values() if n.type == node_type]

    def get_incoming_edges(self, node_id: str, edge_type: Optional[EdgeType] = None) -> list[Edge]:
        """Get all edges pointing to a node."""
        edges = [e for e in self.edges if e.target_id == node_id]
        if edge_type:
            edges = [e for e in edges if e.type == edge_type]
        return edges

    def get_outgoing_edges(self, node_id: str, edge_type: Optional[EdgeType] = None) -> list[Edge]:
        """Get all edges from a node."""
        edges = [e for e in self.edges if e.source_id == node_id]
        if edge_type:
            edges = [e for e in edges if e.type == edge_type]
        return edges

    def to_dict(self) -> dict:
        """Export graph as dictionary."""
        return {
            "nodes": [
                {
                    "id": n.id,
                    "name": n.name,
                    "type": n.type.value,
                    "file_path": n.file_path,
                    "line_start": n.line_start,
                    "line_end": n.line_end,
                    "language": n.language,
                    "metadata": n.metadata,
                }
                for n in self.nodes.values()
            ],
            "edges": [
                {
                    "source": e.source_id,
                    "target": e.target_id,
                    "type": e.type.value,
                    "metadata": e.metadata,
                }
                for e in self.edges
            ],
        }

    def stats(self) -> dict:
        """Get graph statistics."""
        return {
            "node_count": len(self.nodes),
            "edge_count": len(self.edges),
            "nodes_by_type": {
                nt.value: len(self.get_nodes_by_type(nt))
                for nt in NodeType
            },
        }
