"""AST/Regex-based parser for code analysis.

NOTE: This is a simplified MVP parser. For production, integrate Tree-sitter directly
for robust, incremental parsing across all languages.
"""

from pathlib import Path
from typing import Optional, Any
import re
import ast as python_ast


class TreeSitterParser:
    """Code parser using language-specific AST and regex patterns.

    Production version should use Tree-sitter with language grammars.
    This MVP uses Python's ast module + regex for rapid prototyping.
    """

    LANGUAGE_EXTENSIONS = {
        "javascript": ["js", "jsx"],
        "typescript": ["ts", "tsx"],
        "python": ["py"],
        "ruby": ["rb"],
        "go": ["go"],
    }

    def __init__(self, language: str):
        """Initialize parser for a specific language."""
        if language not in self.LANGUAGE_EXTENSIONS:
            raise ValueError(f"Unsupported language: {language}")

        self.language_name = language
        self._query_cache = {}
        self.content = ""
        self.lines = []

    def parse_file(self, file_path: str) -> dict:
        """Parse a file and return a tree-like structure."""
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            self.content = f.read()
            self.lines = self.content.split("\n")
        return {"type": "file", "path": file_path}

    def parse_string(self, content: str) -> dict:
        """Parse a string and return a tree-like structure."""
        self.content = content
        self.lines = content.split("\n")
        return {"type": "file", "content": ""}

    def extract_functions(self, tree: dict) -> list[dict]:
        """Extract function definitions from the content."""
        if self.language_name in ("javascript", "typescript"):
            return self._extract_js_functions()
        elif self.language_name == "python":
            return self._extract_python_functions()
        elif self.language_name == "ruby":
            return self._extract_ruby_functions()
        return []

    def extract_calls(self, tree: dict) -> list[dict]:
        """Extract function calls from the content."""
        if self.language_name in ("javascript", "typescript"):
            return self._extract_js_calls()
        elif self.language_name == "python":
            return self._extract_python_calls()
        elif self.language_name == "ruby":
            return self._extract_ruby_calls()
        return []

    def extract_imports(self, tree: dict) -> list[dict]:
        """Extract import statements from the content."""
        if self.language_name in ("javascript", "typescript"):
            return self._extract_js_imports()
        elif self.language_name == "python":
            return self._extract_python_imports()
        elif self.language_name == "ruby":
            return self._extract_ruby_imports()
        return []

    def extract_classes(self, tree: dict) -> list[dict]:
        """Extract class definitions from the content."""
        if self.language_name in ("javascript", "typescript"):
            return self._extract_js_classes()
        elif self.language_name == "python":
            return self._extract_python_classes()
        elif self.language_name == "ruby":
            return self._extract_ruby_classes()
        return []

    # JavaScript/TypeScript extraction methods
    def _extract_js_functions(self) -> list[dict]:
        """Extract JavaScript/TypeScript functions using regex."""
        patterns = [
            r"(?:async\s+)?function\s+(\w+)\s*\(",
            r"(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>",
        ]

        functions = []
        for line_num, line in enumerate(self.lines):
            for pattern in patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    functions.append({
                        "name": match.group(1),
                        "start_line": line_num,
                        "end_line": line_num,
                        "start_col": match.start(),
                        "end_col": match.end(),
                    })
        return functions

    def _extract_js_calls(self) -> list[dict]:
        """Extract JavaScript function calls using regex."""
        pattern = r"(\w+)\s*\("
        calls = []

        for line_num, line in enumerate(self.lines):
            if line.strip().startswith("//"):
                continue
            matches = re.finditer(pattern, line)
            for match in matches:
                name = match.group(1)
                if name not in ("if", "for", "while", "switch", "catch", "function"):
                    calls.append({
                        "name": name,
                        "start_line": line_num,
                        "end_line": line_num,
                        "start_col": match.start(),
                        "end_col": match.end(),
                    })
        return calls

    def _extract_js_imports(self) -> list[dict]:
        """Extract JavaScript imports using regex."""
        patterns = [
            r"import\s+.*\s+from\s+['\"]([^'\"]+)['\"]",
            r"require\s*\(['\"]([^'\"]+)['\"]\)",
        ]

        imports = []
        for line_num, line in enumerate(self.lines):
            for pattern in patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    imports.append({
                        "module": match.group(1),
                        "start_line": line_num,
                        "end_line": line_num,
                    })
        return imports

    def _extract_js_classes(self) -> list[dict]:
        """Extract JavaScript classes using regex."""
        pattern = r"class\s+(\w+)(?:\s+extends\s+\w+)?\s*\{"
        classes = []

        for line_num, line in enumerate(self.lines):
            matches = re.finditer(pattern, line)
            for match in matches:
                classes.append({
                    "name": match.group(1),
                    "start_line": line_num,
                    "end_line": line_num,
                })
        return classes

    # Python extraction methods
    def _extract_python_functions(self) -> list[dict]:
        """Extract Python functions using ast module."""
        functions = []
        try:
            tree = python_ast.parse(self.content)
            for node in python_ast.walk(tree):
                if isinstance(node, python_ast.FunctionDef):
                    functions.append({
                        "name": node.name,
                        "start_line": node.lineno - 1,
                        "end_line": node.end_lineno - 1 if node.end_lineno else node.lineno - 1,
                        "start_col": node.col_offset,
                        "end_col": node.end_col_offset or node.col_offset,
                    })
        except SyntaxError:
            functions = self._extract_python_functions_regex()
        return functions

    def _extract_python_functions_regex(self) -> list[dict]:
        """Fallback regex-based Python function extraction."""
        pattern = r"def\s+(\w+)\s*\("
        functions = []
        for line_num, line in enumerate(self.lines):
            matches = re.finditer(pattern, line)
            for match in matches:
                functions.append({
                    "name": match.group(1),
                    "start_line": line_num,
                    "end_line": line_num,
                    "start_col": match.start(),
                    "end_col": match.end(),
                })
        return functions

    def _extract_python_calls(self) -> list[dict]:
        """Extract Python function calls using regex."""
        pattern = r"(\w+)\s*\("
        calls = []
        for line_num, line in enumerate(self.lines):
            if line.strip().startswith("#"):
                continue
            matches = re.finditer(pattern, line)
            for match in matches:
                name = match.group(1)
                if name not in ("if", "for", "while", "with", "except", "def"):
                    calls.append({
                        "name": name,
                        "start_line": line_num,
                        "end_line": line_num,
                        "start_col": match.start(),
                        "end_col": match.end(),
                    })
        return calls

    def _extract_python_imports(self) -> list[dict]:
        """Extract Python imports using regex."""
        patterns = [
            r"^import\s+(\w+)",
            r"^from\s+(\w+)\s+import",
        ]

        imports = []
        for line_num, line in enumerate(self.lines):
            for pattern in patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    imports.append({
                        "module": match.group(1),
                        "start_line": line_num,
                        "end_line": line_num,
                    })
        return imports

    def _extract_python_classes(self) -> list[dict]:
        """Extract Python classes using ast module."""
        classes = []
        try:
            tree = python_ast.parse(self.content)
            for node in python_ast.walk(tree):
                if isinstance(node, python_ast.ClassDef):
                    classes.append({
                        "name": node.name,
                        "start_line": node.lineno - 1,
                        "end_line": node.end_lineno - 1 if node.end_lineno else node.lineno - 1,
                    })
        except SyntaxError:
            classes = self._extract_python_classes_regex()
        return classes

    def _extract_python_classes_regex(self) -> list[dict]:
        """Fallback regex-based Python class extraction."""
        pattern = r"class\s+(\w+)"
        classes = []
        for line_num, line in enumerate(self.lines):
            matches = re.finditer(pattern, line)
            for match in matches:
                classes.append({
                    "name": match.group(1),
                    "start_line": line_num,
                    "end_line": line_num,
                })
        return classes

    # Ruby extraction methods (regex-based)
    def _extract_ruby_functions(self) -> list[dict]:
        """Extract Ruby methods using regex."""
        pattern = r"def\s+(\w+)"
        functions = []
        for line_num, line in enumerate(self.lines):
            matches = re.finditer(pattern, line)
            for match in matches:
                functions.append({
                    "name": match.group(1),
                    "start_line": line_num,
                    "end_line": line_num,
                    "start_col": match.start(),
                    "end_col": match.end(),
                })
        return functions

    def _extract_ruby_calls(self) -> list[dict]:
        """Extract Ruby method calls using regex."""
        pattern = r"(\w+)(?:\s+|\()"
        calls = []
        for line_num, line in enumerate(self.lines):
            if line.strip().startswith("#"):
                continue
            matches = re.finditer(pattern, line)
            for match in matches:
                calls.append({
                    "name": match.group(1),
                    "start_line": line_num,
                    "end_line": line_num,
                    "start_col": match.start(),
                    "end_col": match.end(),
                })
        return calls

    def _extract_ruby_imports(self) -> list[dict]:
        """Extract Ruby requires using regex."""
        patterns = [
            r"require\s+['\"]([^'\"]+)['\"]",
            r"require_relative\s+['\"]([^'\"]+)['\"]",
        ]

        imports = []
        for line_num, line in enumerate(self.lines):
            for pattern in patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    imports.append({
                        "module": match.group(1),
                        "start_line": line_num,
                        "end_line": line_num,
                    })
        return imports

    def _extract_ruby_classes(self) -> list[dict]:
        """Extract Ruby classes using regex."""
        pattern = r"class\s+(\w+)"
        classes = []
        for line_num, line in enumerate(self.lines):
            matches = re.finditer(pattern, line)
            for match in matches:
                classes.append({
                    "name": match.group(1),
                    "start_line": line_num,
                    "end_line": line_num,
                })
        return classes
