"""Build code graphs from parsed source files."""

from pathlib import Path
from typing import Optional
import json

from codegraph.graph.graph_model import Graph, Node, Edge, NodeType, EdgeType
from codegraph.parsers.tree_sitter_parser import TreeSitterParser
from codegraph.analysis.call_graph import CallGraphBuilder as CallGraphAnalyzer


class GraphBuilder:
    """Build code dependency graphs from source files."""

    # Language to file extension mapping
    LANGUAGE_EXTENSIONS = {
        "javascript": [".js", ".jsx"],
        "typescript": [".ts", ".tsx"],
        "python": [".py"],
        "ruby": [".rb"],
        "go": [".go"],
    }

    def __init__(self):
        self.graph = Graph()
        self.parsers = {}
        self.file_nodes = {}  # Track files we've processed
        self.function_nodes = {}  # Track functions by (file, name)

    def analyze_directory(self, directory: str, languages: Optional[list[str]] = None, analyze_calls: bool = True) -> Graph:
        """Analyze a directory and build a code graph."""
        directory_path = Path(directory)

        if not directory_path.is_dir():
            raise ValueError(f"Directory not found: {directory}")

        # Default to all languages if not specified
        if languages is None:
            languages = list(self.LANGUAGE_EXTENSIONS.keys())

        # Find all source files
        files_to_analyze = self._find_source_files(directory_path, languages)

        # Analyze each file
        for file_path in files_to_analyze:
            self._analyze_file(file_path)

        # Build relationships between nodes
        self._build_relationships()

        # Analyze function calls if requested
        if analyze_calls:
            self._analyze_calls(directory)

        return self.graph

    def analyze_file(self, file_path: str) -> Graph:
        """Analyze a single file and add it to the graph."""
        self._analyze_file(Path(file_path))
        self._build_relationships()
        return self.graph

    def _analyze_file(self, file_path: Path) -> None:
        """Analyze a single file and extract its structure."""
        # Determine language
        language = self._detect_language(file_path)
        if not language:
            return

        # Get parser for language
        if language not in self.parsers:
            self.parsers[language] = TreeSitterParser(language)
        parser = self.parsers[language]

        # Parse file
        try:
            tree = parser.parse_file(str(file_path))
        except Exception as e:
            print(f"Failed to parse {file_path}: {e}")
            return

        # Add file node
        file_node = Node(
            id=f"file:{file_path}",
            name=file_path.name,
            type=NodeType.FILE,
            file_path=str(file_path),
            line_start=0,
            line_end=0,
            language=language,
        )
        self.graph.add_node(file_node)
        self.file_nodes[str(file_path)] = file_node

        # Extract and add functions
        functions = parser.extract_functions(tree)
        for func in functions:
            func_id = f"function:{file_path}:{func['name']}:{func['start_line']}"
            func_node = Node(
                id=func_id,
                name=func["name"],
                type=NodeType.FUNCTION,
                file_path=str(file_path),
                line_start=func["start_line"],
                line_end=func["end_line"],
                language=language,
            )
            self.graph.add_node(func_node)
            self.function_nodes[(str(file_path), func["name"])] = func_node

            # Add "defines" edge from file to function
            define_edge = Edge(
                source_id=file_node.id,
                target_id=func_node.id,
                type=EdgeType.DEFINES,
            )
            self.graph.add_edge(define_edge)

        # Extract and add classes
        classes = parser.extract_classes(tree)
        for cls in classes:
            cls_id = f"class:{file_path}:{cls['name']}:{cls['start_line']}"
            cls_node = Node(
                id=cls_id,
                name=cls["name"],
                type=NodeType.CLASS,
                file_path=str(file_path),
                line_start=cls["start_line"],
                line_end=cls["end_line"],
                language=language,
            )
            self.graph.add_node(cls_node)

            # Add "defines" edge from file to class
            define_edge = Edge(
                source_id=file_node.id,
                target_id=cls_node.id,
                type=EdgeType.DEFINES,
            )
            self.graph.add_edge(define_edge)

        # Extract imports
        imports = parser.extract_imports(tree)
        for imp in imports:
            import_id = f"import:{file_path}:{imp['module']}:{imp['start_line']}"
            import_node = Node(
                id=import_id,
                name=imp["module"],
                type=NodeType.IMPORT,
                file_path=str(file_path),
                line_start=imp["start_line"],
                line_end=imp["end_line"],
                language=language,
            )
            self.graph.add_node(import_node)

            # Add "imports" edge from file to import
            import_edge = Edge(
                source_id=file_node.id,
                target_id=import_node.id,
                type=EdgeType.IMPORTS,
            )
            self.graph.add_edge(import_edge)

    def _build_relationships(self) -> None:
        """Build call relationships between functions."""
        # This is a simplified version - full implementation would need more analysis
        # For now, we've built the basic structure
        pass

    def _analyze_calls(self, directory: str) -> None:
        """Analyze function calls and add CALLS edges."""
        try:
            analyzer = CallGraphAnalyzer(self.graph)
            analyzer.build_from_directory(directory)
        except Exception as e:
            print(f"Warning: Call graph analysis failed: {e}")

    def _find_source_files(self, directory: Path, languages: list[str]) -> list[Path]:
        """Find all source files in a directory."""
        extensions = set()
        for lang in languages:
            if lang in self.LANGUAGE_EXTENSIONS:
                extensions.update(self.LANGUAGE_EXTENSIONS[lang])

        files = []
        for ext in extensions:
            files.extend(directory.rglob(f"*{ext}"))

        # Filter out common directories to skip
        skip_dirs = {"node_modules", ".git", ".venv", "venv", "__pycache__", ".pytest_cache"}
        return [
            f for f in files
            if not any(skip_part in f.parts for skip_part in skip_dirs)
        ]

    def _detect_language(self, file_path: Path) -> Optional[str]:
        """Detect the programming language of a file."""
        suffix = file_path.suffix.lower()
        for language, extensions in self.LANGUAGE_EXTENSIONS.items():
            if suffix in extensions:
                return language
        return None

    def export_json(self, output_path: str) -> None:
        """Export the graph as JSON."""
        with open(output_path, "w") as f:
            json.dump(self.graph.to_dict(), f, indent=2)
