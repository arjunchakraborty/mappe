from __future__ import annotations

import argparse
import io
import os
import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple, List

import pandas as pd

try:
    # Use fastmcp as an alias for mcp.server.fastmcp to allow 'from fastmcp import ...' style usage
    import mcp.server.fastmcp as fastmcp
    from mcp.server.fastmcp import FastMCP
    from mcp.server.fastmcp.resources import Resource, TextResource
    globals()["TextResource"] = TextResource  # Ensure available for type hints
except Exception as e:  # pragma: no cover - import error surfaced at runtime
    print(e)
    raise RuntimeError(
        "The 'mcp' package is required. Please install with: pip install mcp"
    ) from e


SUPPORTED_EXTENSIONS = {".csv", ".tsv", ".json", ".parquet"}
HIGH_LEVEL_FOLDERS = {"Acquisition", "Behavior", "Customers", "Marketing", "Sales"}

def _sanitize_dataset_name(name: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in name)
    safe = safe.strip("_.-") or "dataset"
    return safe

    
def get_high_level_domain(name: str) -> Optional[str]:
    for folder in HIGH_LEVEL_FOLDERS:
        if folder in name:
            return folder
    return None


@dataclass
class LoadedFile:
    path: Path
    format: str
    rows: int
    cols: int


class DataFrameRegistry:
    def __init__(self, business_name: str) -> None:
        self._frames: Dict[str, pd.DataFrame] = {}
        self._files: Dict[str, LoadedFile] = {}
        self._business_name = business_name

    def list_names(self) -> List[str]:
        return sorted(self._frames.keys())

    def get(self, name: str) -> pd.DataFrame:
        if name not in self._frames:
            raise KeyError(f"Dataset not found: {name}")
        return self._frames[name]

    def info(self, name: str) -> LoadedFile:
        if name not in self._files:
            df = self.get(name)
            return LoadedFile(path=Path("<memory>"), format="unknown", rows=int(df.shape[0]), cols=int(df.shape[1]))
        return self._files[name]

    def _register(self, desired_name: str, df: pd.DataFrame, src: Path, fmt: str) -> str:
        base = _sanitize_dataset_name(desired_name)
        final = base
        suffix = 1
        while final in self._frames:
            suffix += 1
            final = f"{base}_{suffix}"
        self._frames[final] = df
        self._files[final] = LoadedFile(path=src, format=fmt, rows=int(df.shape[0]), cols=int(df.shape[1]))
        return final

    def load_directory(self, directory: str, business_name:str) -> Dict[str, Dict[str, str]]:
        root = Path(directory).expanduser().resolve()
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Directory not found: {directory}")

        loaded: Dict[str, Dict[str, str]] = {}
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            domain = get_high_level_domain(root.stem)
            ext = path.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue
            try:
                print(f"printing file {path}")
                name = path.stem
                if ext == ".csv" or ext == ".tsv":
                    sep = "," if ext == ".csv" else "\t"
                    df = pd.read_csv(path, sep=sep)
                    reg = self._register(name, df, path, fmt="csv" if sep == "," else "tsv")
                elif ext == ".json":
                    # Attempt to read as records; fallback to general read_json
                    try:
                        df = pd.read_json(path, orient="records", lines=False)
                    except Exception:
                        df = pd.read_json(path)
                    reg = self._register(name, df, path, fmt="json")
                elif ext == ".parquet":
                    df = pd.read_parquet(path)
                    reg = self._register(name, df, path, fmt="parquet")
                else:
                    continue
                info = self._files[reg]
                loaded[reg] = {
                    "path": str(info.path),
                    "format": info.format,
                    "rows": str(info.rows),
                    "cols": str(info.cols),
                    "business_name" : business_name,
                    "domain": domain
                }
            except Exception as e:  # continue on individual file errors
                loaded[str(path)] = {"error": str(e)}
        return loaded


class BusinessRegistryCollection:
    """Collection of DataFrameRegistry instances keyed by business name."""
    
    def __init__(self):
        self._registries: Dict[str, DataFrameRegistry] = {}
    
    def get_registry(self, business_name: str) -> DataFrameRegistry:
        """Get or create a registry for the given business name."""
        if business_name not in self._registries:
            self._registries[business_name] = DataFrameRegistry(business_name)
        return self._registries[business_name]
    
    def list_businesses(self) -> List[str]:
        """List all business names that have registries."""
        return sorted(self._registries.keys())
    
    def has_business(self, business_name: str) -> bool:
        """Check if a business has a registry."""
        return business_name in self._registries


REGISTRY_COLLECTION = BusinessRegistryCollection()
mcp = FastMCP("mappe-pandas-server")


@mcp.tool()
def load_dir(path: str, business_name: str) -> Dict[str, Dict[str, str]]:
    """Load all CSV/TSV/JSON/Parquet files under a directory into in-memory DataFrames.

    Returns a mapping of dataset name to basic info (path, format, rows, cols).
    """
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    return registry.load_directory(path, business_name)


@mcp.tool()
def list_businesses() -> list[str]:
    """List all business names that have data loaded."""
    return REGISTRY_COLLECTION.list_businesses()


@mcp.tool()
def list_datasets(business_name: str) -> list[str]:
    """List the names of all loaded datasets for a business."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    return registry.list_names()


@mcp.tool()
def info(name: str, business_name: str) -> Dict[str, str]:
    """Return path/format/shape information for a dataset."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    meta = registry.info(name)
    return {
        "name": name,
        "path": str(meta.path),
        "format": meta.format,
        "rows": str(meta.rows),
        "cols": str(meta.cols),
    }


@mcp.tool()
def columns(name: str, business_name: str) -> list[str]:
    """List column names for a dataset."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    df = registry.get(name)
    return [str(c) for c in df.columns]


@mcp.tool()
def head(name: str, business_name: str, n: int = 20) -> str:
    """Return the first n rows as CSV (no index)."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    df = registry.get(name)
    return df.head(n).to_csv(index=False)


@mcp.tool()
def tail(name: str, business_name: str, n: int = 20) -> str:
    """Return the last n rows as CSV (no index)."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    df = registry.get(name)
    return df.tail(n).to_csv(index=False)


@mcp.tool()
def describe(name: str, business_name: str, include_all: bool = True) -> str:
    """Return pandas describe() as CSV. Set include_all=False to restrict to numeric."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    df = registry.get(name)
    if include_all:
        desc = df.describe(include="all")
    else:
        desc = df.describe()
    return desc.to_csv()


@mcp.tool()
def sample(name: str, business_name: str, n: int = 10, random_state: Optional[int] = None) -> str:
    """Return a random sample as CSV."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    df = registry.get(name)
    return df.sample(n=n, random_state=random_state).to_csv(index=False)


@mcp.tool()
def query(name: str, business_name: str, expr: str, n: int = 50) -> str:
    """Filter rows using pandas DataFrame.query expression; return first n as CSV."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    df = registry.get(name)
    try:
        res = df.query(expr)
    except Exception as e:
        return f"Query error: {e}"
    return res.head(n).to_csv(index=False)


@mcp.tool()
def list_resources() -> list[Resource]:
    """List all available resources organized by business and domain (HIGH_LEVEL_FOLDERS)."""
    resources: list[Resource] = []
    
    # Get all businesses
    businesses = REGISTRY_COLLECTION.list_businesses()
    
    for business_name in businesses:
        registry = REGISTRY_COLLECTION.get_registry(business_name)
        
        # Group datasets by domain (HIGH_LEVEL_FOLDER)
        domain_datasets = {}
        for dataset_name in registry.list_names():
            meta = registry.info(dataset_name)
            # Extract domain from the path or use a default
            domain = "General"  # Default domain
            if hasattr(meta, 'path') and meta.path != Path("<memory>"):
                path_parts = Path(meta.path).parts
                for folder in HIGH_LEVEL_FOLDERS:
                    if folder in path_parts:
                        domain = folder
                        break
            
            if domain not in domain_datasets:
                domain_datasets[domain] = []
            domain_datasets[domain].append((dataset_name, meta))
        
        # Create resources for each domain
        for domain, datasets in domain_datasets.items():
            # Create a domain-level resource
            domain_uri = f"business://{business_name}/{domain}"
            resources.append(
                Resource(
                    uri=domain_uri,
                    name=f"{business_name} - {domain} Data",
                    description=f"{domain} domain data for {business_name} ({len(datasets)} datasets)",
                    mimeType="application/json",
                )
            )
            
            # Create individual dataset resources within the domain
            for dataset_name, meta in datasets:
                dataset_uri = f"business://{business_name}/{domain}/{dataset_name}"
                resources.append(
                    Resource(
                        uri=dataset_uri,
                        name=f"{dataset_name} ({domain})",
                        description=f"{meta.format} {meta.rows}x{meta.cols} from {meta.path}",
                        mimeType="text/csv",
                    )
                )
    
    return resources


@mcp.resource("business://{business_name}/{domain}/")
def read_domain_resource(business_name: str, domain: str):
    """Read a domain-level resource. Returns metadata about all datasets in the domain."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    
    # Find all datasets in this domain
    domain_datasets = []
    for dataset_name in registry.list_names():
        meta = registry.info(dataset_name)
        # Check if this dataset belongs to the requested domain
        dataset_domain = "General"
        if hasattr(meta, 'path') and meta.path != Path("<memory>"):
            path_parts = Path(meta.path).parts
            for folder in HIGH_LEVEL_FOLDERS:
                if folder in path_parts:
                    dataset_domain = folder
                    break
        
        if dataset_domain == domain:
            domain_datasets.append({
                "name": dataset_name,
                "format": meta.format,
                "rows": meta.rows,
                "cols": meta.cols,
                "path": str(meta.path)
            })
    
    if not domain_datasets:
        return [TextResource(
            uri=f"business://{business_name}/{domain}/",
            name=f"{business_name} - {domain} (Empty)",
            text=f"No datasets found in {domain} domain for {business_name}", 
            mimeType="text/plain"
        )]
    
    # Return domain metadata as JSON
    import json
    domain_info = {
        "business": business_name,
        "domain": domain,
        "dataset_count": len(domain_datasets),
        "datasets": domain_datasets
    }

    
    return [TextResource(
        text=json.dumps(domain_info, indent=2), 
        mimeType="application/json",
        uri=f"business://{business_name}/{domain}/",
        name=f"{business_name} - {domain}"
        )]


@mcp.resource("business://{business_name}/{domain}/{dataset_name}")
def read_dataset_resource(business_name: str, domain: str, dataset_name: str):
    """Read a specific dataset resource as CSV."""
    registry = REGISTRY_COLLECTION.get_registry(business_name)
    
    try:
        df = registry.get(dataset_name)
        csv_text = df.head(100).to_csv(index=False)
        return [TextResource(mimeType="text/csv", uri=f"business://{business_name}/{domain}/{dataset_name}", name=f"{dataset_name}", text=csv_text )]
    except KeyError:
        return [TextResource(
            uri=f"business://{business_name}/{domain}/{dataset_name}",
            name=f"{dataset_name} (Not Found)",
            text=f"Dataset '{dataset_name}' not found in {domain} domain for {business_name}", 
            mimeType="text/csv"
        )]
    except Exception as e:
        return [TextResource(
            uri=f"business://{business_name}/{domain}/{dataset_name}",
            name=f"{dataset_name} (Error)",
            text=f"Error reading dataset: {str(e)}", 
            mimeType="text/plain"
        )]


def _auto_load_initial_data(initial_dir: Optional[str], business_name: Optional[str]) -> None:
    path = initial_dir or os.getenv("MAPPE_MCP_DATA_DIR")
    if path and business_name:
        try:
            registry = REGISTRY_COLLECTION.get_registry(business_name)
            registry.load_directory(path, business_name)
            print(f"mcp server data loaded for business: {business_name}")
        except Exception as e:
            print(f"Failed to load initial data for {business_name}: {e}")
            # Non-fatal during startup; server can still be used via load_dir tool
            pass


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="mappe pandas MCP server")
    parser.add_argument(
        "--data-dir",
        type=str,
        default="/users/a0c1fjt/work/mappe/data/Avalon_Sunshine",
        help="Optional directory to eagerly load datasets from on startup",
    )

    parser.add_argument(
        "--business-name",
        type=str,
        default="Avalon_Sunshine",
        help="Optional name of the business to load data for on startup",
    )

    args = parser.parse_args(argv)
    _auto_load_initial_data(args.data_dir, args.business_name)
    mcp.run()


if __name__ == "__main__":
    main()


