"""Resolve module imports and cross-file references."""

from typing import Dict, List, Optional, Set
from pathlib import Path
import json
import re


class ModuleResolver:
    """Resolve imports and locate module definitions."""

    def __init__(self, root_paths: List[str]):
        """Initialize with root paths to search for modules."""
        self.root_paths = [Path(p) for p in root_paths]
        self.module_cache: Dict[str, str] = {}  # module_name -> file_path
        self.index_modules()

    def index_modules(self) -> None:
        """Build a cache of available modules."""
        for root in self.root_paths:
            if not root.is_dir():
                continue

            # Index JavaScript/TypeScript modules
            for file in root.rglob("*.js"):
                self._index_js_module(file)
            for file in root.rglob("*.ts"):
                self._index_ts_module(file)

            # Index Python modules
            for file in root.rglob("*.py"):
                self._index_python_module(file)

            # Index package.json for Node modules
            for pkg_file in root.rglob("package.json"):
                self._index_package_json(pkg_file)

    def _index_js_module(self, file_path: Path) -> None:
        """Index a JavaScript file as a module."""
        # Use file name without extension as module name
        module_name = file_path.stem
        self.module_cache[module_name] = str(file_path)

    def _index_ts_module(self, file_path: Path) -> None:
        """Index a TypeScript file as a module."""
        module_name = file_path.stem
        self.module_cache[module_name] = str(file_path)

    def _index_python_module(self, file_path: Path) -> None:
        """Index a Python file as a module."""
        if file_path.name == "__init__.py":
            module_name = file_path.parent.name
        else:
            module_name = file_path.stem
        self.module_cache[module_name] = str(file_path)

    def _index_package_json(self, pkg_file: Path) -> None:
        """Index packages from package.json."""
        try:
            with open(pkg_file) as f:
                data = json.load(f)
                name = data.get("name", "")
                if name:
                    self.module_cache[name] = str(pkg_file.parent)
        except (json.JSONDecodeError, IOError):
            pass

    def resolve_import(
        self,
        import_path: str,
        importing_file: str,
        language: str
    ) -> Optional[str]:
        """Resolve an import statement to a file path."""
        if language in ("javascript", "typescript"):
            return self._resolve_js_import(import_path, importing_file)
        elif language == "python":
            return self._resolve_python_import(import_path, importing_file)
        return None

    def _resolve_js_import(self, import_path: str, importing_file: str) -> Optional[str]:
        """Resolve a JavaScript import."""
        importing_dir = Path(importing_file).parent

        # Relative import (./file or ../file)
        if import_path.startswith("."):
            resolved = (importing_dir / import_path).resolve()
            # Try different extensions
            for ext in [".js", ".ts", ".jsx", ".tsx", "/index.js", "/index.ts"]:
                candidate = Path(str(resolved) + ext)
                if candidate.exists():
                    return str(candidate)
            return None

        # Absolute import or node_modules
        if import_path in self.module_cache:
            return self.module_cache[import_path]

        # Try common patterns
        for root in self.root_paths:
            candidate = root / import_path
            for ext in [".js", ".ts", ".jsx", ".tsx"]:
                file_candidate = Path(str(candidate) + ext)
                if file_candidate.exists():
                    return str(file_candidate)

        return None

    def _resolve_python_import(self, import_path: str, importing_file: str) -> Optional[str]:
        """Resolve a Python import."""
        importing_dir = Path(importing_file).parent

        # Convert import path to file path
        # e.g., "foo.bar.baz" -> "foo/bar/baz.py"
        parts = import_path.split(".")

        # Try relative imports first
        if import_path.startswith("."):
            # Remove leading dots
            relative_parts = import_path.lstrip(".").split(".")
            if relative_parts and relative_parts[0]:
                resolved = (importing_dir / "/".join(relative_parts) + ".py").resolve()
                if resolved.exists():
                    return str(resolved)

        # Try absolute imports
        for root in self.root_paths:
            candidate = root / "/".join(parts)
            if (candidate / "__init__.py").exists():
                return str(candidate / "__init__.py")
            if (str(candidate) + ".py") in [str(f) for f in root.rglob("*.py")]:
                return str(candidate) + ".py"

        # Check module cache
        if parts[0] in self.module_cache:
            return self.module_cache[parts[0]]

        return None

    def get_imported_modules(self, file_path: str, language: str) -> List[Dict]:
        """Get all modules imported by a file."""
        imports = []
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            if language in ("javascript", "typescript"):
                imports = self._extract_js_imports(content, file_path)
            elif language == "python":
                imports = self._extract_python_imports(content, file_path)

        except IOError:
            pass

        return imports

    def _extract_js_imports(self, content: str, importing_file: str) -> List[Dict]:
        """Extract JavaScript imports from file content."""
        imports = []
        patterns = [
            r"import\s+.*\s+from\s+['\"]([^'\"]+)['\"]",
            r"require\s*\(['\"]([^'\"]+)['\"]\)",
        ]

        for pattern in patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                import_path = match.group(1)
                resolved = self.resolve_import(import_path, importing_file, "javascript")
                imports.append({
                    "import_path": import_path,
                    "resolved_path": resolved,
                    "line": content[:match.start()].count("\n") + 1,
                })

        return imports

    def _extract_python_imports(self, content: str, importing_file: str) -> List[Dict]:
        """Extract Python imports from file content."""
        imports = []
        patterns = [
            r"^import\s+(\w+)",
            r"^from\s+(\w+)\s+import",
        ]

        for line_num, line in enumerate(content.split("\n"), 1):
            for pattern in patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    import_path = match.group(1)
                    resolved = self.resolve_import(import_path, importing_file, "python")
                    imports.append({
                        "import_path": import_path,
                        "resolved_path": resolved,
                        "line": line_num,
                    })

        return imports
