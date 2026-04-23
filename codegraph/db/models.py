from dataclasses import dataclass, asdict, field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class NodeType(Enum):
    """Types of code nodes."""
    FILE = "file"
    CLASS = "class"
    FUNCTION = "function"
    VARIABLE = "variable"
    IMPORT = "import"


class EdgeType(Enum):
    """Types of relationships between nodes."""
    CALLS = "calls"
    DEFINES = "defines"
    USES = "uses"
    IMPORTS = "imports"
    DATA_FLOW = "data_flow"
    RETURNS = "returns"


class HTTPMethod(Enum):
    """HTTP methods for API endpoints."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


@dataclass
class Repository:
    """A code repository being analyzed."""
    name: str
    url: Optional[str] = None
    language: Optional[str] = None
    analyzed_at: Optional[datetime] = None
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CodeFile:
    """A source code file in a repository."""
    repo_id: str
    file_path: str
    language: Optional[str] = None
    content_hash: Optional[str] = None
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CodeNode:
    """A code element (function, class, variable, etc)."""
    file_id: str
    name: str
    type: NodeType
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    signature: Optional[str] = None
    docstring: Optional[str] = None
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data['type'] = self.type.value if isinstance(self.type, NodeType) else self.type
        return data


@dataclass
class CodeEdge:
    """A relationship between two code nodes."""
    source_id: str
    target_id: str
    edge_type: EdgeType
    id: Optional[str] = None
    created_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data['edge_type'] = self.edge_type.value if isinstance(self.edge_type, EdgeType) else self.edge_type
        return data


@dataclass
class Feature:
    """An API endpoint or feature."""
    repo_id: str
    method: HTTPMethod
    endpoint: str
    description: Optional[str] = None
    service: Optional[str] = None
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data['method'] = self.method.value if isinstance(self.method, HTTPMethod) else self.method
        return data


@dataclass
class FeatureImplementation:
    """Links a feature to its implementation code."""
    feature_id: str
    node_id: str
    implementation_type: Optional[str] = None
    id: Optional[str] = None
    created_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Embedding:
    """Vector embedding for a code node."""
    node_id: str
    embedding: List[float]
    embedding_type: str = "code"
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FeatureEmbedding:
    """Vector embedding for a feature."""
    feature_id: str
    embedding: List[float]
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return asdict(self)
