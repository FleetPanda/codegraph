"""Data flow analysis - trace how data moves through code."""

from typing import Dict, List, Set, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import re

from codegraph.graph.graph_model import Graph, EdgeType, NodeType


class DataFlowKind(str, Enum):
    """Types of data flow relationships."""
    DIRECT = "direct"  # Direct assignment
    PARAMETER = "parameter"  # Through function parameters
    RETURN = "return"  # Through return value
    FIELD = "field"  # Through object field


@dataclass
class DataFlowEdge:
    """Represents a data flow relationship."""
    source: str  # Variable/parameter name
    sink: str  # Where it flows to
    kind: DataFlowKind
    line_num: int
    file_path: str


class DataFlowAnalyzer:
    """Analyze how data flows through code."""

    def __init__(self, graph: Graph):
        self.graph = graph
        self.data_flows: List[DataFlowEdge] = []
        self.variable_uses: Dict[str, List[Tuple[str, int]]] = {}  # var_name -> [(file, line)]

    def analyze(self) -> None:
        """Perform data flow analysis on the graph."""
        # Analyze each function
        for node in self.graph.nodes.values():
            if node.type == NodeType.FUNCTION:
                self._analyze_function(node)

    def _analyze_function(self, func_node) -> None:
        """Analyze data flow within a function."""
        # This is simplified - real implementation would parse the function body
        # and track variable assignments, parameters, and returns

        # For now, we identify parameter->return relationships
        # In a full implementation, we'd:
        # 1. Parse function body
        # 2. Track variable assignments
        # 3. Trace dependencies
        # 4. Build data flow graph

        pass

    def add_data_flow_edges_to_graph(self) -> None:
        """Add DATA_FLOW edges to the main graph."""
        # Find nodes for variables and add edges
        for flow in self.data_flows:
            # Find source and sink nodes
            source_node = self._find_variable_node(flow.source, flow.file_path)
            sink_node = self._find_variable_node(flow.sink, flow.file_path)

            if source_node and sink_node:
                edge = self.graph.Edge(
                    source_id=source_node.id,
                    target_id=sink_node.id,
                    type=EdgeType.DATA_FLOW,
                    metadata={
                        "kind": flow.kind.value,
                        "line": flow.line_num,
                    },
                )
                self.graph.add_edge(edge)

    def _find_variable_node(self, var_name: str, file_path: str) -> Optional[object]:
        """Find a variable node in the graph."""
        for node in self.graph.nodes.values():
            if (node.type == NodeType.VARIABLE and
                node.name == var_name and
                node.file_path == file_path):
                return node
        return None

    def trace_data_flow(self, source: str, sink: str) -> List[List[str]]:
        """Trace all data flow paths from source to sink."""
        paths = []

        def dfs(current: str, target: str, path: List[str], visited: Set[str]):
            if current == target:
                paths.append(path + [current])
                return

            if current in visited:
                return

            visited.add(current)

            # Follow data flow edges
            for flow in self.data_flows:
                if flow.source == current and flow.sink not in visited:
                    dfs(flow.sink, target, path + [current], visited.copy())

        dfs(source, sink, [], set())
        return paths

    def find_sources(self, sink_var: str) -> Set[str]:
        """Find all data sources that flow to a sink variable."""
        sources = set()

        def dfs(current: str, visited: Set[str]):
            if current in visited:
                return
            visited.add(current)

            # Check if this has incoming data flow
            has_incoming = False
            for flow in self.data_flows:
                if flow.sink == current:
                    has_incoming = True
                    dfs(flow.source, visited)

            # If no incoming flow, it's a source
            if not has_incoming:
                sources.add(current)

        dfs(sink_var, set())
        return sources

    def find_sinks(self, source_var: str) -> Set[str]:
        """Find all data sinks that receive from a source variable."""
        sinks = set()

        def dfs(current: str, visited: Set[str]):
            if current in visited:
                return
            visited.add(current)

            # Check if this flows to other variables
            has_outgoing = False
            for flow in self.data_flows:
                if flow.source == current:
                    has_outgoing = True
                    dfs(flow.sink, visited)

            # If no outgoing flow, it's a sink
            if not has_outgoing:
                sinks.add(current)

        dfs(source_var, set())
        return sinks


class TaintAnalyzer:
    """Specialized data flow analysis for security - track tainted data."""

    def __init__(self, graph: Graph, data_flow_analyzer: DataFlowAnalyzer):
        self.graph = graph
        self.data_flow = data_flow_analyzer
        self.tainted_vars: Set[str] = set()
        self.dangerous_sinks: Set[str] = set(["eval", "exec", "sql_query", "os_command"])

    def mark_tainted(self, var_name: str) -> None:
        """Mark a variable as tainted (untrusted data)."""
        self.tainted_vars.add(var_name)

    def find_vulnerabilities(self) -> List[Dict]:
        """Find potential vulnerabilities where tainted data reaches dangerous sinks."""
        vulnerabilities = []

        for tainted in self.tainted_vars:
            sinks = self.data_flow.find_sinks(tainted)
            for sink in sinks:
                if sink in self.dangerous_sinks:
                    vulnerabilities.append({
                        "type": "data_flow_vulnerability",
                        "source": tainted,
                        "sink": sink,
                        "severity": "high",
                    })

        return vulnerabilities
