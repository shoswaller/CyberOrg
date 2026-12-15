"""Read GPS samples without interpreting their quality."""

import csv
from itertools import dropwhile


def read_rows(path):
    """Yield raw CSV rows, including samples with missing values."""
    with open(path, encoding="utf-8-sig", newline="") as source:
        lines = dropwhile(lambda line: not line.strip(), source)
        rows = csv.DictReader(lines)
        try:
            missing = {"fix", "satellites", "hdop"}.difference(rows.fieldnames or [])
            if missing:
                raise ValueError("CSV 缺少必需列 " + ", ".join(sorted(missing)))
            yield from rows
        except csv.Error as exc:
            raise ValueError(f"CSV 解析失败 {exc}") from exc
