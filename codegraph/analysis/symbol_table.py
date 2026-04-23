"""Symbol table for scope resolution and name tracking."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Set
from enum import Enum


class SymbolKind(str, Enum):
    """Types of symbols in code."""
    FUNCTION = "function"
    CLASS = "class"
    VARIABLE = "variable"
    PARAMETER = "parameter"
    IMPORT = "import"


@dataclass
class Symbol:
    """Represents a named entity (function, variable, etc.)."""
    name: str
    kind: SymbolKind
    file_path: str
    line_num: int
    scope_id: str  # Scope this symbol belongs to
    metadata: Dict = field(default_factory=dict)


@dataclass
class Scope:
    """Represents a scope (file, function, block)."""
    id: str  # Unique scope ID
    name: str
    kind: str  # "file", "function", "class", "block"
    parent_id: Optional[str] = None  # Parent scope
    file_path: str = ""
    line_start: int = 0
    line_end: int = 0
    symbols: Dict[str, Symbol] = field(default_factory=dict)
    children: Set[str] = field(default_factory=set)

    def add_symbol(self, symbol: Symbol) -> None:
        """Add a symbol to this scope."""
        self.symbols[symbol.name] = symbol

    def get_symbol(self, name: str) -> Optional[Symbol]:
        """Get a symbol by name in this scope."""
        return self.symbols.get(name)

    def resolve_symbol(self, name: str, scope_tree: "ScopeTree") -> Optional[Symbol]:
        """Resolve a symbol, looking up the scope chain."""
        # Check current scope
        if name in self.symbols:
            return self.symbols[name]

        # Check parent scope
        if self.parent_id:
            parent = scope_tree.get_scope(self.parent_id)
            if parent:
                return parent.resolve_symbol(name, scope_tree)

        return None


class ScopeTree:
    """Manages scope hierarchy and symbol resolution."""

    def __init__(self):
        self.scopes: Dict[str, Scope] = {}
        self.scope_counter = 0
        self.current_scope_id: Optional[str] = None

    def create_scope(
        self,
        name: str,
        kind: str,
        file_path: str = "",
        parent_id: Optional[str] = None,
        line_start: int = 0,
        line_end: int = 0,
    ) -> str:
        """Create a new scope and return its ID."""
        self.scope_counter += 1
        scope_id = f"{kind}_{self.scope_counter}"

        scope = Scope(
            id=scope_id,
            name=name,
            kind=kind,
            parent_id=parent_id,
            file_path=file_path,
            line_start=line_start,
            line_end=line_end,
        )

        self.scopes[scope_id] = scope

        # Add to parent's children
        if parent_id and parent_id in self.scopes:
            self.scopes[parent_id].children.add(scope_id)

        self.current_scope_id = scope_id
        return scope_id

    def add_symbol(self, symbol: Symbol) -> None:
        """Add a symbol to the current scope."""
        if self.current_scope_id:
            scope = self.scopes.get(self.current_scope_id)
            if scope:
                scope.add_symbol(symbol)

    def get_scope(self, scope_id: str) -> Optional[Scope]:
        """Get a scope by ID."""
        return self.scopes.get(scope_id)

    def get_current_scope(self) -> Optional[Scope]:
        """Get the current scope."""
        if self.current_scope_id:
            return self.scopes.get(self.current_scope_id)
        return None

    def pop_scope(self) -> None:
        """Pop back to parent scope."""
        if self.current_scope_id:
            scope = self.scopes.get(self.current_scope_id)
            if scope and scope.parent_id:
                self.current_scope_id = scope.parent_id

    def resolve_symbol(self, name: str) -> Optional[Symbol]:
        """Resolve a symbol from the current scope."""
        if self.current_scope_id:
            scope = self.scopes.get(self.current_scope_id)
            if scope:
                return scope.resolve_symbol(name, self)
        return None

    def all_symbols(self, kind: Optional[SymbolKind] = None) -> list[Symbol]:
        """Get all symbols, optionally filtered by kind."""
        symbols = []
        for scope in self.scopes.values():
            for symbol in scope.symbols.values():
                if kind is None or symbol.kind == kind:
                    symbols.append(symbol)
        return symbols

    def get_functions_in_file(self, file_path: str) -> list[Symbol]:
        """Get all functions defined in a file."""
        symbols = []
        for scope in self.scopes.values():
            if scope.file_path == file_path:
                for symbol in scope.symbols.values():
                    if symbol.kind == SymbolKind.FUNCTION:
                        symbols.append(symbol)
        return symbols

    def get_classes_in_file(self, file_path: str) -> list[Symbol]:
        """Get all classes defined in a file."""
        symbols = []
        for scope in self.scopes.values():
            if scope.file_path == file_path:
                for symbol in scope.symbols.values():
                    if symbol.kind == SymbolKind.CLASS:
                        symbols.append(symbol)
        return symbols
