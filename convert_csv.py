"""Одноразовый конвертер mse_valid.csv -> mse_valid.dat.

Формат .dat: gzip-сжатый JSON вида
    {
        "version": 1,
        "exams": ["название 1", "название 2", ...],
        "index": {"A00": [0, 5, 12], "A01": [3, 7], ...}
    }
где "exams" — словарь уникальных названий обследований,
а "index" — код МКБ -> список индексов в "exams".
"""
import ast
import csv
import gzip
import json

CSV_PATH = "mse_valid.csv"
DAT_PATH = "mse_valid.dat"


def parse_exams(raw: str):
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return ast.literal_eval(raw)


def main():
    exams_list: list[str] = []
    exams_id: dict[str, int] = {}
    index: dict[str, set[int]] = {}

    with open(CSV_PATH, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            mkb = row["mkb"]
            bucket = index.setdefault(mkb, set())
            for name in parse_exams(row["code"]):
                idx = exams_id.get(name)
                if idx is None:
                    idx = len(exams_list)
                    exams_id[name] = idx
                    exams_list.append(name)
                bucket.add(idx)

    payload = {
        "version": 1,
        "exams": exams_list,
        "index": {mkb: sorted(idxs) for mkb, idxs in index.items()},
    }

    with gzip.open(DAT_PATH, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Готово: {DAT_PATH}")
    print(f"  уникальных обследований: {len(exams_list)}")
    print(f"  кодов МКБ: {len(index)}")


if __name__ == "__main__":
    main()
