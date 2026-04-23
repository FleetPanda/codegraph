"""Code analysis - symbol resolution, call graphs, and data flow."""

from codegraph.analysis.symbol_table import ScopeTree, Symbol, SymbolKind
from codegraph.analysis.call_graph import CallGraphBuilder
from codegraph.analysis.data_flow import DataFlowAnalyzer, TaintAnalyzer
from codegraph.analysis.module_resolver import ModuleResolver

__all__ = [
    "ScopeTree",
    "Symbol",
    "SymbolKind",
    "CallGraphBuilder",
    "DataFlowAnalyzer",
    "TaintAnalyzer",
    "ModuleResolver",
]
