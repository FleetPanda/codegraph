"""Command-line interface for Codegraph."""

import click
import json
from pathlib import Path

from codegraph.graph.builder import GraphBuilder
from codegraph.analysis.call_graph import CallGraphBuilder


@click.group()
@click.version_option()
def cli():
    """Codegraph - Multi-language code dependency analysis."""
    pass


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="Output file for JSON export",
)
@click.option(
    "--languages",
    "-l",
    multiple=True,
    type=click.Choice(["javascript", "typescript", "python", "ruby", "go"]),
    help="Languages to analyze (default: all)",
)
@click.option(
    "--serve",
    is_flag=True,
    help="Start web UI server",
)
@click.option(
    "--port",
    type=int,
    default=8000,
    help="Port for web server (default: 8000)",
)
def analyze(path: str, output: str, languages: tuple, serve: bool, port: int):
    """Analyze a repository and build a code graph."""
    click.echo(f"Analyzing {path}...")

    builder = GraphBuilder()
    languages_list = list(languages) if languages else None

    # Check if path is a file or directory
    path_obj = Path(path)
    if path_obj.is_file():
        graph = builder.analyze_file(path)
    else:
        graph = builder.analyze_directory(path, languages=languages_list)

    # Print stats
    stats = graph.stats()
    click.echo(f"✓ Found {stats['node_count']} nodes and {stats['edge_count']} edges")
    for node_type, count in stats["nodes_by_type"].items():
        if count > 0:
            click.echo(f"  - {node_type}: {count}")

    # Export if requested
    if output:
        builder.export_json(output)
        click.echo(f"✓ Exported to {output}")

    # Start server if requested
    if serve:
        click.echo(f"Starting server on http://localhost:{port}")
        serve_graph(graph, port)
    else:
        click.echo("Use --serve to start the web UI")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.argument("query", type=str)
@click.option(
    "--languages",
    "-l",
    multiple=True,
    type=click.Choice(["javascript", "typescript", "python", "ruby", "go"]),
)
def search(path: str, query: str, languages: tuple):
    """Search for functions, classes, or files in a repository."""
    click.echo(f"Searching for '{query}' in {path}...")

    builder = GraphBuilder()
    languages_list = list(languages) if languages else None

    path_obj = Path(path)
    if path_obj.is_file():
        graph = builder.analyze_file(path)
    else:
        graph = builder.analyze_directory(path, languages=languages_list)

    # Search
    results = []
    for node in graph.nodes.values():
        if query.lower() in node.name.lower():
            results.append(node)

    if not results:
        click.echo(f"No results found for '{query}'")
        return

    click.echo(f"Found {len(results)} results:")
    for node in results:
        click.echo(f"  - {node.name} ({node.type.value}) at {node.file_path}:{node.line_start}")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="Output file for JSON export",
)
def inspect(path: str, output: str):
    """Inspect the structure of a single file."""
    click.echo(f"Inspecting {path}...")

    builder = GraphBuilder()
    graph = builder.analyze_file(path)

    stats = graph.stats()
    click.echo(f"File structure:")
    click.echo(f"  Nodes: {stats['node_count']}")
    click.echo(f"  Edges: {stats['edge_count']}")

    click.echo("\nNodes by type:")
    for node_type, count in stats["nodes_by_type"].items():
        if count > 0:
            click.echo(f"  {node_type}: {count}")
            for node in graph.get_nodes_by_type(node_type):
                click.echo(f"    - {node.name}")

    if output:
        builder.export_json(output)
        click.echo(f"✓ Exported to {output}")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.argument("function_name", type=str)
def calls(path: str, function_name: str):
    """Show all functions called by a given function."""
    click.echo(f"Functions called by '{function_name}':")

    builder = GraphBuilder()
    path_obj = Path(path)
    if path_obj.is_file():
        graph = builder.analyze_file(path)
    else:
        graph = builder.analyze_directory(path)

    # Use call graph analyzer
    call_analyzer = CallGraphBuilder(graph)
    called = call_analyzer.get_call_chain(function_name)

    if called:
        for func in sorted(called):
            click.echo(f"  → {func}")
    else:
        click.echo(f"  (no functions called)")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.argument("function_name", type=str)
def callers(path: str, function_name: str):
    """Show all functions that call a given function."""
    click.echo(f"Functions that call '{function_name}':")

    builder = GraphBuilder()
    path_obj = Path(path)
    if path_obj.is_file():
        graph = builder.analyze_file(path)
    else:
        graph = builder.analyze_directory(path)

    # Use call graph analyzer
    call_analyzer = CallGraphBuilder(graph)
    callers_list = call_analyzer.get_callers(function_name)

    if callers_list:
        for func in sorted(callers_list):
            click.echo(f"  ← {func}")
    else:
        click.echo(f"  (no callers)")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.argument("start", type=str)
@click.argument("end", type=str)
def paths(path: str, start: str, end: str):
    """Find all call paths from one function to another."""
    click.echo(f"Call paths from '{start}' to '{end}':")

    builder = GraphBuilder()
    path_obj = Path(path)
    if path_obj.is_file():
        graph = builder.analyze_file(path)
    else:
        graph = builder.analyze_directory(path)

    # Use call graph analyzer
    call_analyzer = CallGraphBuilder(graph)
    paths_found = call_analyzer.find_call_paths(start, end)

    if paths_found:
        for i, path_list in enumerate(paths_found, 1):
            click.echo(f"  Path {i}: {' → '.join(path_list)}")
    else:
        click.echo(f"  (no paths found)")


def serve_graph(graph, port: int = 8000):
    """Start the web UI server."""
    try:
        import uvicorn
        from codegraph.server.app import create_app
    except ImportError:
        click.echo("Error: FastAPI not installed. Install with: pip install codegraph[server]")
        return

    app = create_app(graph)
    uvicorn.run(app, host="0.0.0.0", port=port)


def main():
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
