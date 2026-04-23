"""Build call graphs from code analysis."""

from typing import Dict, List, Set, Optional
from dataclasses import dataclass
from pathlib import Path
import re

from codegraph.parsers.tree_sitter_parser import TreeSitterParser
from codegraph.analysis.symbol_table import ScopeTree, Symbol, SymbolKind
from codegraph.graph.graph_model import Node, Edge, Graph, NodeType, EdgeType


@dataclass
class FunctionSignature:
    """Function signature with parameters and return type info."""
    name: str
    file_path: str
    line_num: int
    parameters: List[str]
    metadata: Dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class CallGraphBuilder:
    """Build call graphs from analyzed code."""

    def __init__(self, graph: Graph):
        self.graph = graph
        self.scope_tree = ScopeTree()
        self.function_signatures: Dict[str, FunctionSignature] = {}
        self.call_sites: List[tuple] = []  # (caller, callee, line_num, file)
        self.parsers = {}

    def build_from_directory(self, directory: str, languages: Optional[List[str]] = None) -> Graph:
        """Build call graph for a directory."""
        from codegraph.graph.builder import GraphBuilder

        # First build the basic graph
        basic_builder = GraphBuilder()
        self.graph = basic_builder.analyze_directory(directory, languages)

        # Then enhance with call relationships
        self._analyze_calls()

        return self.graph

    def build_from_file(self, file_path: str) -> Graph:
        """Build call graph for a single file."""
        from codegraph.graph.builder import GraphBuilder

        # First build the basic graph
        basic_builder = GraphBuilder()
        self.graph = basic_builder.analyze_file(file_path)

        # Then enhance with call relationships
        self._analyze_calls()

        return self.graph

    def _analyze_calls(self) -> None:
        """Analyze all files in the graph and extract call relationships."""
        # Group nodes by file
        files = {}
        for node in self.graph.nodes.values():
            if node.type == NodeType.FILE:
                files[node.file_path] = node

        # Analyze each file
        for file_path in files.keys():
            self._analyze_file_calls(file_path)

        # Add call edges to graph
        self._add_call_edges()

    def _analyze_file_calls(self, file_path: str) -> None:
        """Analyze calls in a specific file."""
        try:
            # Detect language
            language = self._detect_language(file_path)
            if not language:
                return

            # Get parser
            if language not in self.parsers:
                self.parsers[language] = TreeSitterParser(language)
            parser = self.parsers[language]

            # Parse file
            tree = parser.parse_file(file_path)

            # Extract functions
            functions = parser.extract_functions(tree)
            for func in functions:
                sig = FunctionSignature(
                    name=func["name"],
                    file_path=file_path,
                    line_num=func["start_line"],
                    parameters=[],  # Would need deeper parsing for params
                )
                self.function_signatures[f"{file_path}:{func['name']}"] = sig

            # Extract calls
            calls = parser.extract_calls(tree)
            for call in calls:
                # Try to resolve which function is being called
                callee_key = self._resolve_call_target(call["name"], file_path, language)
                if callee_key:
                    # Find the enclosing function
                    caller_func = self._find_enclosing_function(file_path, call["start_line"])
                    if caller_func:
                        caller_key = f"{file_path}:{caller_func['name']}"
                        self.call_sites.append((caller_key, callee_key, call["start_line"], file_path))

        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")

    def _resolve_call_target(self, call_name: str, file_path: str, language: str) -> Optional[str]:
        """Try to resolve which function a call is targeting."""
        # First, check functions in the same file
        for key, sig in self.function_signatures.items():
            if sig.file_path == file_path and sig.name == call_name:
                return key

        # If not found in same file, it could be from an import
        # This would need more sophisticated import resolution
        return None

    def _find_enclosing_function(self, file_path: str, line_num: int) -> Optional[dict]:
        """Find which function encloses a given line."""
        functions = []
        for node in self.graph.nodes.values():
            if (node.type == NodeType.FUNCTION and
                node.file_path == file_path and
                node.line_start <= line_num <= node.line_end):
                functions.append({
                    "name": node.name,
                    "line_start": node.line_start,
                    "line_end": node.line_end,
                })

        # Return the innermost (longest range) function
        if functions:
            return max(functions, key=lambda f: f["line_end"] - f["line_start"])

        return None

    def _add_call_edges(self) -> None:
        """Add CALLS edges to the graph for all discovered call sites."""
        for caller_key, callee_key, line_num, file_path in self.call_sites:
            # Find the corresponding nodes
            caller_node = None
            callee_node = None

            for node in self.graph.nodes.values():
                if caller_node is None and node.type == NodeType.FUNCTION:
                    if node.file_path == file_path and node.name == caller_key.split(":")[-1]:
                        caller_node = node

                if callee_node is None and node.type == NodeType.FUNCTION:
                    # Extract name from callee_key
                    callee_name = callee_key.split(":")[-1]
                    if node.name == callee_name:
                        callee_node = node

                if caller_node and callee_node:
                    break

            # Add edge if both nodes exist
            if caller_node and callee_node:
                edge = Edge(
                    source_id=caller_node.id,
                    target_id=callee_node.id,
                    type=EdgeType.CALLS,
                    metadata={"line": line_num},
                )
                self.graph.add_edge(edge)

    def _detect_language(self, file_path: str) -> Optional[str]:
        """Detect the language of a file."""
        suffix = Path(file_path).suffix.lower()
        language_map = {
            ".js": "javascript",
            ".jsx": "javascript",
            ".ts": "typescript",
            ".tsx": "typescript",
            ".py": "python",
            ".rb": "ruby",
            ".go": "go",
        }
        return language_map.get(suffix)

    def get_call_chain(self, function_name: str) -> List[str]:
        """Get all functions called by a given function."""
        called = set()

        for node in self.graph.nodes.values():
            if node.type == NodeType.FUNCTION and node.name == function_name:
                edges = self.graph.get_outgoing_edges(node.id, edge_type=EdgeType.CALLS)
                for edge in edges:
                    target_node = self.graph.get_node(edge.target_id)
                    if target_node:
                        called.add(target_node.name)

        return list(called)

    def get_callers(self, function_name: str) -> List[str]:
        """Get all functions that call a given function."""
        callers = set()

        for node in self.graph.nodes.values():
            if node.type == NodeType.FUNCTION and node.name == function_name:
                edges = self.graph.get_incoming_edges(node.id, edge_type=EdgeType.CALLS)
                for edge in edges:
                    source_node = self.graph.get_node(edge.source_id)
                    if source_node:
                        callers.add(source_node.name)

        return list(callers)

    def find_call_paths(self, start: str, end: str, max_depth: int = 5) -> List[List[str]]:
        """Find all call paths from start function to end function."""
        paths = []

        def dfs(current: str, target: str, path: List[str], depth: int):
            if depth > max_depth:
                return

            if current == target:
                paths.append(path + [current])
                return

            for called in self.get_call_chain(current):
                if called not in path:  # Avoid cycles
                    dfs(called, target, path + [current], depth + 1)

        dfs(start, end, [], 0)
        return paths
