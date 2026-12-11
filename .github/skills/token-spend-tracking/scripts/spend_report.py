#!/usr/bin/env python3
"""Offline normalized token-cost estimates; no network, publishing or dmtools."""

import argparse
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

METRICS = ("prompt", "completion", "cacheRead", "requests")
RATES = ("input", "output", "cacheRead")


def read_json(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite nonnegative number")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{label} must be a finite nonnegative number")
    return value


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("row at must be a timezone-aware ISO timestamp")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.utcoffset() is None:
        raise ValueError("row at must include a timezone")
    return result.astimezone(timezone.utc).isoformat()


def normalize(ledger):
    if not isinstance(ledger, dict):
        raise ValueError("ledger/history must be an object of key -> row list")
    for key, rows in ledger.items():
        if not isinstance(key, str) or not key or not isinstance(rows, list):
            raise ValueError("each ledger key must name a row list")
        for raw in rows:
            if not isinstance(raw, dict):
                raise ValueError(f"{key}: row must be an object")
            row = dict(raw)
            if not isinstance(row.get("leg"), str) or not row["leg"]:
                raise ValueError(f"{key}: row leg must be a nonempty string")
            row["at"] = timestamp(row.get("at"))
            for field in ("id", "model", "source"):
                if row.get(field) is not None and not isinstance(row[field], str):
                    raise ValueError(f"{key}: {field} must be a string or null")
            for field in METRICS:
                if row.get(field) is not None:
                    number(row[field], f"{key}: {field}")
            yield key, row


def merge_rows(ledger, history):
    found = {}
    for source in (history, ledger):
        for key, row in normalize(source):
            identity = (key, row["id"]) if row.get("id") else (
                key, row["leg"], row["at"]
            )
            if identity in found and found[identity] != row:
                raise ValueError(f"{key}: conflicting duplicate row {identity}")
            found[identity] = row
    return [(identity[0], row) for identity, row in found.items()]


def validate_pricing(pricing):
    if not isinstance(pricing, dict):
        raise ValueError("pricing must be a model -> rates object")
    for model, rates in pricing.items():
        if rates is None:
            continue
        if not isinstance(rates, dict) or any(rate not in rates for rate in RATES):
            raise ValueError(f"{model}: pricing needs input/output/cacheRead")
        for rate in RATES:
            number(rates[rate], f"{model}: {rate} price")


def cost(row, pricing):
    model = row.get("model")
    rates = pricing.get(model) if model and model != "default" else None
    if rates is None or any(row.get(field) is None for field in METRICS[:3]):
        return None
    result = (
        row["prompt"] * rates["input"]
        + row["completion"] * rates["output"]
        + row["cacheRead"] * rates["cacheRead"]
    ) / 1_000_000
    return number(result, "estimated row cost")


def aggregate(items):
    result = {
        "rows": len(items),
        "estimatedCost": sum(value for _, value in items if value is not None),
        "unpricedRows": sum(value is None for _, value in items),
        "unknownSourceRows": sum(not row.get("source") for row, _ in items),
        "metricRows": {},
    }
    number(result["estimatedCost"], "aggregate cost")
    for field in METRICS:
        values = [row[field] for row, _ in items if row.get(field) is not None]
        result[field] = sum(values) if values else None
        if values:
            number(result[field], f"aggregate {field}")
        result["metricRows"][field] = len(values)
    complete_cache = bool(items) and all(
        result["metricRows"][field] == len(items)
        for field in ("prompt", "cacheRead")
    )
    denominator = result["prompt"] + result["cacheRead"] if complete_cache else 0
    result["cacheHitRatio"] = (
        result["cacheRead"] / denominator if denominator else None
    )
    result["partial"] = (
        not items
        or bool(result["unpricedRows"] or result["unknownSourceRows"])
        or any(count < len(items) for count in result["metricRows"].values())
    )
    return result


def report(ledger, pricing, history, daily_budget=None, key_budget=None):
    validate_pricing(pricing)
    for label, budget in (("daily budget", daily_budget), ("key budget", key_budget)):
        if budget is not None:
            number(budget, label)
    rows = merge_rows(ledger, history)
    buckets = {"byDay": {}, "byLeg": {}, "byKey": {}}
    items = []
    for key, row in rows:
        item = (row, cost(row, pricing))
        items.append(item)
        for bucket, value in (
            ("byDay", row["at"][:10]), ("byLeg", row["leg"]), ("byKey", key)
        ):
            buckets[bucket].setdefault(value, []).append(item)
    out = {
        "schemaVersion": 1,
        "costBasis": "estimated token cost; excludes unpriced rows and other billing",
        "totals": aggregate(items),
        **{
            bucket: {key: aggregate(values) for key, values in sorted(groups.items())}
            for bucket, groups in buckets.items()
        },
        "alerts": [],
    }
    for bucket, budget in (("byDay", daily_budget), ("byKey", key_budget)):
        if budget is not None:
            for key, values in out[bucket].items():
                if values["estimatedCost"] > budget:
                    out["alerts"].append({
                        "type": "estimated-cost-budget",
                        "scope": bucket, "key": key,
                        "estimatedCost": values["estimatedCost"],
                        "budget": budget, "partial": values["partial"],
                    })
    merged = {}
    for key, row in rows:
        merged.setdefault(key, []).append(row)
    return out, merged


def write_json(path, data):
    target = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=target.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, indent=2, allow_nan=False)
            stream.write("\n")
        os.replace(temporary, target)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True)
    parser.add_argument("--pricing")
    parser.add_argument("--history")
    parser.add_argument("--write-history", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--daily-budget", type=float)
    parser.add_argument("--key-budget", type=float)
    args = parser.parse_args(argv)
    if args.write_history and not args.history:
        parser.error("--write-history requires an existing --history file")
    try:
        inputs = [Path(p).resolve() for p in (args.ledger, args.pricing, args.history) if p]
        if len(set(inputs)) != len(inputs):
            raise ValueError("ledger, pricing and history must be distinct files")
        if args.output and Path(args.output).resolve() in inputs:
            raise ValueError("--output must not overwrite an input file")
        out, history = report(
            read_json(args.ledger),
            read_json(args.pricing) if args.pricing else {},
            read_json(args.history) if args.history else {},
            args.daily_budget, args.key_budget,
        )
        if args.write_history:
            write_json(args.history, history)
        if args.output:
            write_json(args.output, out)
        else:
            print(json.dumps(out, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
