"""FastAPI application for serving code graphs."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import json

from codegraph.graph.graph_model import Graph, NodeType, EdgeType


class SearchRequest(BaseModel):
    """Request model for search."""
    query: str
    node_type: Optional[str] = None


class SearchResult(BaseModel):
    """Result model for search."""
    id: str
    name: str
    type: str
    file_path: str
    line_start: int
    line_end: int


class DataFlowRequest(BaseModel):
    """Request model for data flow tracing."""
    source_id: str
    sink_id: str


class ImpactRequest(BaseModel):
    """Request model for impact analysis."""
    node_id: str


def create_app(graph: Graph) -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Codegraph API",
        description="API for code graph analysis",
        version="0.1.0",
    )

    # Store graph in app state
    app.state.graph = graph

    @app.get("/api/health")
    def health():
        """Health check endpoint."""
        return {"status": "ok"}

    @app.get("/api/graph")
    def get_graph():
        """Get the entire graph as JSON."""
        return app.state.graph.to_dict()

    @app.get("/api/graph/stats")
    def get_stats():
        """Get graph statistics."""
        return app.state.graph.stats()

    @app.post("/api/search")
    def search(request: SearchRequest):
        """Search for nodes in the graph."""
        graph = app.state.graph
        results = []

        for node in graph.nodes.values():
            if request.query.lower() in node.name.lower():
                if request.node_type and node.type.value != request.node_type:
                    continue

                results.append(
                    SearchResult(
                        id=node.id,
                        name=node.name,
                        type=node.type.value,
                        file_path=node.file_path,
                        line_start=node.line_start,
                        line_end=node.line_end,
                    )
                )

        return {"query": request.query, "results": results, "count": len(results)}

    @app.get("/api/node/{node_id}")
    def get_node(node_id: str):
        """Get a specific node by ID."""
        graph = app.state.graph
        node = graph.get_node(node_id)

        if not node:
            raise HTTPException(status_code=404, detail="Node not found")

        return {
            "id": node.id,
            "name": node.name,
            "type": node.type.value,
            "file_path": node.file_path,
            "line_start": node.line_start,
            "line_end": node.line_end,
            "language": node.language,
            "metadata": node.metadata,
        }

    @app.get("/api/node/{node_id}/incoming")
    def get_incoming_edges(node_id: str, edge_type: Optional[str] = None):
        """Get all edges pointing to a node."""
        graph = app.state.graph
        node = graph.get_node(node_id)

        if not node:
            raise HTTPException(status_code=404, detail="Node not found")

        # Convert edge_type string to enum if provided
        et = None
        if edge_type:
            try:
                et = EdgeType(edge_type)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid edge type: {edge_type}")

        edges = graph.get_incoming_edges(node_id, edge_type=et)

        return {
            "node_id": node_id,
            "edges": [
                {
                    "source": e.source_id,
                    "target": e.target_id,
                    "type": e.type.value,
                    "metadata": e.metadata,
                }
                for e in edges
            ],
            "count": len(edges),
        }

    @app.get("/api/node/{node_id}/outgoing")
    def get_outgoing_edges(node_id: str, edge_type: Optional[str] = None):
        """Get all edges from a node."""
        graph = app.state.graph
        node = graph.get_node(node_id)

        if not node:
            raise HTTPException(status_code=404, detail="Node not found")

        # Convert edge_type string to enum if provided
        et = None
        if edge_type:
            try:
                et = EdgeType(edge_type)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid edge type: {edge_type}")

        edges = graph.get_outgoing_edges(node_id, edge_type=et)

        return {
            "node_id": node_id,
            "edges": [
                {
                    "source": e.source_id,
                    "target": e.target_id,
                    "type": e.type.value,
                    "metadata": e.metadata,
                }
                for e in edges
            ],
            "count": len(edges),
        }

    @app.get("/api/functions")
    def get_functions():
        """Get all functions in the graph."""
        graph = app.state.graph
        functions = graph.get_nodes_by_type(NodeType.FUNCTION)

        return {
            "count": len(functions),
            "functions": [
                {
                    "id": f.id,
                    "name": f.name,
                    "file_path": f.file_path,
                    "line_start": f.line_start,
                    "line_end": f.line_end,
                }
                for f in functions
            ],
        }

    @app.get("/api/classes")
    def get_classes():
        """Get all classes in the graph."""
        graph = app.state.graph
        classes = graph.get_nodes_by_type(NodeType.CLASS)

        return {
            "count": len(classes),
            "classes": [
                {
                    "id": c.id,
                    "name": c.name,
                    "file_path": c.file_path,
                    "line_start": c.line_start,
                    "line_end": c.line_end,
                }
                for c in classes
            ],
        }

    @app.get("/")
    def root():
        """Serve the web UI."""
        # In production, serve the built React UI
        return {"message": "Codegraph API Server", "docs": "/docs"}

    return app
