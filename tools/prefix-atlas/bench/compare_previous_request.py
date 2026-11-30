"""Compare Prefix Atlas with a cache that keeps only the preceding arrival's prefix."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--block-size", required=True, type=int)
    parser.add_argument("--capacities", default="512,2048,8192,65536")
    parser.add_argument("--cli", default="prefix-atlas")
    args = parser.parse_args()
    output = subprocess.check_output(
        [args.cli, str(args.trace), "--block-size", str(args.block_size),
         "--capacities", args.capacities], text=True,
    )
    rows = list(csv.DictReader(io.StringIO(output)))
    # Keep file order among equal arrival times, as in the CLI.
    requests = []
    with args.trace.open(encoding="utf-8") as source:
        for line in source:
            request = json.loads(line)
            count = request["input_length"] // args.block_size
            requests.append((request["timestamp"], request["hash_ids"][:count]))
    requests.sort(key=lambda request: request[0])
    previous = []
    shared_lengths = []
    references = 0
    for _, path in requests:
        shared = 0
        for a, b in zip(previous, path):
            if a != b:
                break
            shared += 1
        shared_lengths.append(shared)
        references += len(path)
        previous = path
    print("capacity_pages,lru_hits,previous_request_hits,page_references")
    for row in rows:
        capacity = int(row["capacity_pages"])
        adjacent = sum(min(capacity, length) for length in shared_lengths)
        hits = int(row["hits"])
        if int(row["page_references"]) != references or not adjacent <= hits <= references:
            raise ValueError(f"inconsistent hit counts at {capacity} pages")
        print(capacity, hits, adjacent, references, sep=",")


if __name__ == "__main__":
    main()
