"""Extract API features (endpoints) from code."""

import re
from typing import List, Dict, Tuple, Optional
from pathlib import Path


class FeatureMapper:
    """Detect and map API endpoints to their implementation code."""

    def __init__(self):
        # Patterns for different frameworks
        self.patterns = {
            # Express.js: app.get('/path', handler)
            "express": re.compile(
                r"(?:router|app)\.(get|post|put|patch|delete|head|options)\s*\(\s*['\"]([^'\"]+)['\"]",
                re.IGNORECASE,
            ),
            # FastAPI: @app.get('/path')
            "fastapi": re.compile(
                r"@(?:router|app)\.(get|post|put|patch|delete|head|options)\s*\(\s*['\"]([^'\"]+)['\"]",
                re.IGNORECASE,
            ),
            # Flask: @app.route('/path', methods=['GET'])
            "flask": re.compile(
                r"@(?:blueprint|app)\.route\s*\(\s*['\"]([^'\"]+)['\"]",
                re.IGNORECASE,
            ),
            # Fastify: fastify.get('/path', handler)
            "fastify": re.compile(
                r"fastify\.(get|post|put|patch|delete|head|options)\s*\(\s*['\"]([^'\"]+)['\"]",
                re.IGNORECASE,
            ),
            # Django: path('route/', view)
            "django": re.compile(
                r"path\s*\(\s*['\"]([^'\"]+)['\"]",
                re.IGNORECASE,
            ),
        }

    def extract_endpoints(
        self, file_path: str, content: str
    ) -> List[Dict[str, any]]:
        """
        Extract API endpoints from source code.

        Args:
            file_path: Path to the source file
            content: File contents

        Returns:
            List of dicts with {method, endpoint, line_number, framework}
        """
        endpoints = []
        lines = content.split("\n")

        # Try each framework pattern
        for framework, pattern in self.patterns.items():
            for match in pattern.finditer(content):
                # Extract method and endpoint
                groups = match.groups()
                if framework in ["express", "fastapi", "fastify"]:
                    method, endpoint = groups[0].upper(), groups[1]
                elif framework in ["flask", "django"]:
                    endpoint = groups[0]
                    method = "GET"  # Default, would need more context
                else:
                    continue

                # Find line number
                line_num = content[: match.start()].count("\n") + 1

                endpoints.append(
                    {
                        "method": method,
                        "endpoint": endpoint,
                        "line_number": line_num,
                        "framework": framework,
                        "file": file_path,
                    }
                )

        return endpoints

    def extract_handler_name(
        self, content: str, endpoint_match_start: int
    ) -> Optional[str]:
        """Extract handler/controller function name near endpoint definition."""
        # Look for function name after the endpoint definition
        # Pattern: "handler" or "async handler" or handler arrow function
        after_match = content[endpoint_match_start : endpoint_match_start + 500]

        # Function name pattern
        func_pattern = re.compile(r",\s*(\w+)[\s,\)]|function\s+(\w+)|const\s+(\w+)\s*=")
        match = func_pattern.search(after_match)

        if match:
            return match.group(1) or match.group(2) or match.group(3)

        return None

    def find_handler_implementation(
        self, handler_name: str, file_content: str
    ) -> Optional[Tuple[int, int]]:
        """Find line numbers for handler function implementation."""
        lines = file_content.split("\n")

        # Pattern to find function definition
        func_pattern = re.compile(
            rf"(?:^|\s)(?:async\s+)?(?:function\s+)?{re.escape(handler_name)}\s*(?:\(|=)"
        )

        start_line = None
        for i, line in enumerate(lines):
            if func_pattern.search(line):
                start_line = i + 1
                break

        if start_line is None:
            return None

        # Find end of function (simple heuristic: next function or class definition)
        end_line = len(lines)
        for i in range(start_line, len(lines)):
            if i > start_line and re.match(
                r"^\s*(function|class|const|let|var|async\s+function|export)",
                lines[i],
            ):
                end_line = i
                break

        return (start_line, end_line)

    def map_features(
        self, repo_path: str, exclude_dirs: List[str] = None
    ) -> List[Dict[str, any]]:
        """
        Scan repository for all API endpoints.

        Args:
            repo_path: Path to repository root
            exclude_dirs: Directories to skip

        Returns:
            List of features with endpoint, method, file, line numbers
        """
        if exclude_dirs is None:
            exclude_dirs = [
                "node_modules",
                ".git",
                "__pycache__",
                "venv",
                ".venv",
                "dist",
                "build",
            ]

        features = []
        repo_root = Path(repo_path)

        # Find route/controller files
        route_patterns = [
            "**/routes/**/*.{js,ts,py,rb}",
            "**/controllers/**/*.{js,ts,py,rb}",
            "**/api/**/*.{js,ts,py,rb}",
            "**/*route*.{js,ts,py,rb}",
            "**/*handler*.{js,ts,py,rb}",
        ]

        for pattern in route_patterns:
            for file_path in repo_root.glob(pattern):
                # Skip excluded dirs
                if any(exc in str(file_path) for exc in exclude_dirs):
                    continue

                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()

                    endpoints = self.extract_endpoints(str(file_path.relative_to(repo_root)), content)
                    features.extend(endpoints)
                except Exception as e:
                    print(f"Error processing {file_path}: {e}")

        return features

    def infer_service_name(self, endpoint: str, method: str) -> str:
        """Infer service/domain from endpoint path."""
        # Extract first path segment as service hint
        parts = endpoint.strip("/").split("/")

        service_hints = {
            "auth": ["auth", "login", "user", "session"],
            "dispatch": ["dispatch", "task", "order", "job"],
            "payment": ["payment", "invoice", "transaction", "billing"],
            "tracking": ["tracking", "location", "gps", "position"],
            "fleet": ["fleet", "vehicle", "driver", "equipment"],
            "notification": ["notification", "alert", "message", "email"],
        }

        if parts:
            first_segment = parts[0].lower()
            for service, keywords in service_hints.items():
                if any(kw in first_segment for kw in keywords):
                    return service

        return parts[0] if parts else "general"

    def generate_description(self, method: str, endpoint: str) -> str:
        """Generate human-readable description from endpoint."""
        # Remove /api prefix
        path = endpoint.replace("/api", "").strip("/")

        # Convert path to description
        parts = path.split("/")
        operation = method.lower()

        # Map HTTP methods to operations
        operations = {
            "get": "Retrieve",
            "post": "Create",
            "put": "Update",
            "patch": "Modify",
            "delete": "Delete",
        }

        op_word = operations.get(operation, "Manage")

        # Convert snake_case to readable
        resource = " ".join(parts).replace("_", " ").replace("-", " ")

        return f"{op_word} {resource}"
