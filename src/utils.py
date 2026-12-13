import re
from pathlib import Path


def to_snake_case(column_name: str) -> str:
    """
    Convert any raw column header into clean, consistent snake_case.
    Handles units like 'kWh' properly so 'battery_capacity_kWh' -> 'battery_capacity_kwh'.
    """
    name = str(column_name).strip().replace("kWh", "kwh")
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    name = re.sub(r"[^a-zA-Z0-9]+", "_", name)
    return re.sub(r"_+", "_", name).strip("_").lower()


def resolve_project_root() -> Path:
    """
    Automatically find the project root directory whether executed from
    the root terminal or inside the 'notebooks/' directory.
    """
    current = Path.cwd()
    if (current / "data").exists():
        return current
    if (current.parent / "data").exists():
        return current.parent
    raise FileNotFoundError(f"Could not locate 'data/' directory from {current}")
