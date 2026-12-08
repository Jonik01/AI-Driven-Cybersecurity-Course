from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from morpheus_lite.config import load_settings


def _combined_schema(records: list[dict[str, Any]], pa: Any) -> Any:
    records_by_shape: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        records_by_shape[tuple(sorted(record))].append(record)

    schemas = [
        pa.Table.from_pylist(shape_records).schema
        for shape_records in records_by_shape.values()
    ]
    return pa.unify_schemas(schemas)


def main() -> None:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise SystemExit("Install pyarrow to export Parquet files") from exc

    settings = load_settings()
    storage = settings.raw.get("storage", {})
    source = Path(storage.get("audit_jsonl", "data/audit.jsonl"))
    if not source.exists():
        raise SystemExit(f"No audit file found at {source}")

    records = [
        json.loads(line)
        for line in source.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not records:
        raise SystemExit(f"No audit records found in {source}")

    normalized = [json.loads(json.dumps(record, default=str)) for record in records]
    schema = _combined_schema(normalized, pa)
    table = pa.Table.from_pylist(normalized, schema=schema)

    output_directory = Path(storage.get("parquet_directory", "exports"))
    output_directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    output = output_directory / f"morpheus_lite_fixed_{timestamp}.parquet"
    pq.write_table(table, output)
    print(f"Exported {table.num_rows} records to {output}")


if __name__ == "__main__":
    main()
