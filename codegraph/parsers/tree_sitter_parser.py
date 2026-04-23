"""Tree-sitter based parser for multiple languages."""

from pathlib import Path
from typing import Optional, Any
import tree_sitter
import tree_sitter_languages as tsl


class TreeSitterParser:
    """Wrapper around Tree-sitter for code parsing."""

    LANGUAGE_QUERY_MAP = {
        "javascript": "javascript",
        "typescript": "typescript",
        "python": "python",
        "ruby": "ruby",
        "go": "go",
    }

    def __init__(self, language: str):
        """Initialize parser for a specific language."""
        if language not in self.LANGUAGE_QUERY_MAP:
            raise ValueError(f"Unsupported language: {language}")

        self.language_name = language
        self.ts_language = tsl.get_language(self.LANGUAGE_QUERY_MAP[language])
        self.parser = tree_sitter.Parser()
        self.parser.set_language(self.ts_language)
        self._query_cache = {}

    def parse_file(self, file_path: str) -> tree_sitter.Tree:
        """Parse a file and return its syntax tree."""
        with open(file_path, "rb") as f:
            content = f.read()
        return self.parser.parse(content)

    def parse_string(self, content: str) -> tree_sitter.Tree:
        """Parse a string and return its syntax tree."""
        if isinstance(content, str):
            content = content.encode("utf-8")
        return self.parser.parse(content)

    def query(self, tree: tree_sitter.Tree, query_string: str) -> list[Any]:
        """Execute a Tree-sitter query on a tree."""
        query = self.ts_language.query(query_string)
        captures = query.captures(tree.root_node)
        return captures

    def extract_functions(self, tree: tree_sitter.Tree) -> list[dict]:
        """Extract function definitions from the tree."""
        query_string = self._get_query("extract_functions")
        captures = self.query(tree, query_string)

        functions = []
        for node, capture_name in captures:
            if capture_name == "function":
                func_info = {
                    "name": self._get_node_text(node, "name"),
                    "start_line": node.start_point[0],
                    "end_line": node.end_point[0],
                    "start_col": node.start_point[1],
                    "end_col": node.end_point[1],
                    "node": node,
                }
                functions.append(func_info)

        return functions

    def extract_calls(self, tree: tree_sitter.Tree) -> list[dict]:
        """Extract function calls from the tree."""
        query_string = self._get_query("extract_calls")
        captures = self.query(tree, query_string)

        calls = []
        for node, capture_name in captures:
            if capture_name == "call":
                call_info = {
                    "name": self._get_node_text(node),
                    "start_line": node.start_point[0],
                    "end_line": node.end_point[0],
                    "start_col": node.start_point[1],
                    "end_col": node.end_point[1],
                    "node": node,
                }
                calls.append(call_info)

        return calls

    def extract_imports(self, tree: tree_sitter.Tree) -> list[dict]:
        """Extract import statements from the tree."""
        query_string = self._get_query("extract_imports")
        captures = self.query(tree, query_string)

        imports = []
        for node, capture_name in captures:
            if capture_name == "import":
                import_info = {
                    "module": self._get_node_text(node),
                    "start_line": node.start_point[0],
                    "end_line": node.end_point[0],
                    "node": node,
                }
                imports.append(import_info)

        return imports

    def extract_classes(self, tree: tree_sitter.Tree) -> list[dict]:
        """Extract class definitions from the tree."""
        query_string = self._get_query("extract_classes")
        captures = self.query(tree, query_string)

        classes = []
        for node, capture_name in captures:
            if capture_name == "class":
                class_info = {
                    "name": self._get_node_text(node, "name"),
                    "start_line": node.start_point[0],
                    "end_line": node.end_point[0],
                    "node": node,
                }
                classes.append(class_info)

        return classes

    def _get_query(self, query_type: str) -> str:
        """Get a Tree-sitter query by type."""
        if query_type in self._query_cache:
            return self._query_cache[query_type]

        query_map = {
            "extract_functions": self._get_functions_query(),
            "extract_calls": self._get_calls_query(),
            "extract_imports": self._get_imports_query(),
            "extract_classes": self._get_classes_query(),
        }

        if query_type not in query_map:
            raise ValueError(f"Unknown query type: {query_type}")

        query = query_map[query_type]
        self._query_cache[query_type] = query
        return query

    def _get_functions_query(self) -> str:
        """Return Tree-sitter query for extracting functions."""
        if self.language_name in ("javascript", "typescript"):
            return """
            (function_declaration name: (identifier) @name) @function
            (arrow_function) @function
            (function name: (identifier) @name) @function
            """
        elif self.language_name == "python":
            return """
            (function_definition name: (identifier) @name) @function
            """
        elif self.language_name == "ruby":
            return """
            (method_definition name: (identifier) @name) @function
            """
        elif self.language_name == "go":
            return """
            (function_declaration name: (identifier) @name) @function
            """
        return ""

    def _get_calls_query(self) -> str:
        """Return Tree-sitter query for extracting function calls."""
        if self.language_name in ("javascript", "typescript"):
            return """
            (call_expression function: (identifier) @call)
            (call_expression function: (member_expression property: (property_identifier) @call))
            """
        elif self.language_name == "python":
            return """
            (call function: (identifier) @call)
            (call function: (attribute) @call)
            """
        elif self.language_name == "ruby":
            return """
            (method_call method: (identifier) @call)
            """
        elif self.language_name == "go":
            return """
            (call_expression function: (identifier) @call)
            """
        return ""

    def _get_imports_query(self) -> str:
        """Return Tree-sitter query for extracting imports."""
        if self.language_name in ("javascript", "typescript"):
            return """
            (import_statement source: (string) @import)
            (import_statement source: (string (string_fragment) @import))
            """
        elif self.language_name == "python":
            return """
            (import_statement name: (dotted_name) @import)
            (import_statement name: (identifier) @import)
            """
        elif self.language_name == "ruby":
            return """
            (require source: (string) @import)
            """
        elif self.language_name == "go":
            return """
            (import_spec path: (interpreted_string_literal) @import)
            """
        return ""

    def _get_classes_query(self) -> str:
        """Return Tree-sitter query for extracting classes."""
        if self.language_name in ("javascript", "typescript"):
            return """
            (class_declaration name: (identifier) @name) @class
            """
        elif self.language_name == "python":
            return """
            (class_definition name: (identifier) @name) @class
            """
        elif self.language_name == "ruby":
            return """
            (class name: (constant) @name) @class
            """
        elif self.language_name == "go":
            return """
            (type_declaration (type_spec name: (type_identifier) @name)) @class
            """
        return ""

    def _get_node_text(self, node: tree_sitter.Node, child_name: Optional[str] = None) -> str:
        """Extract text from a node or its child."""
        if child_name:
            for child in node.children:
                if hasattr(child, "type") and child.type == child_name:
                    return child.text.decode("utf-8") if isinstance(child.text, bytes) else child.text
            return ""

        text = node.text
        return text.decode("utf-8") if isinstance(text, bytes) else text
