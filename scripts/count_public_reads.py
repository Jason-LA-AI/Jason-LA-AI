"""Aggregate the application's jla_read lines. Run via python -m scripts.count_public_reads FILE."""
import argparse
from collections import Counter
import csv
import re
import sys

from app.discovery import DOCUMENTS, SIGNALS, TAGS
from app.ride_guides import GUIDES

PATHS = DOCUMENTS | set(GUIDES) | {
    "/", "/areas", "/contact", "/gallery", "/ont-airport-transportation", "/private-car-service",
    "/quote", "/services", "/stories", "/student-airport-pickup", "/vehicle",
}
KINDS = set(SIGNALS.values()) | {("unclassified", "UNKNOWN"), ("automation", "OTHER")}
READ = re.compile(
    r"\bjla_read day=(\d{4}-\d{2})-\d{2} path=(/[a-z0-9./-]*) status=([1-5]\d\d) "
    r"client=([a-z_]+) provider=([A-Z]+) via=(tag|referrer|none) source=([A-Z]+)(?=\s|$)"
)


def aggregate(lines):
    counts = Counter()
    for line in lines:
        match = READ.search(line)
        if not match:
            continue
        month, path, status, kind, provider, via, source = match.groups()
        if path in PATHS and (kind, provider) in KINDS and source in TAGS:
            counts[month, path, status, kind, provider, via, source] += 1
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="Plain text UTF-8 application logs")
    args = parser.parse_args()
    with open(args.file, encoding="utf-8") as stream:
        results = aggregate(stream)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("month_pt", "path", "status", "client_hint", "provider_hint", "via", "source_hint", "origin_gets"))
    for key, count in sorted(results.items()):
        writer.writerow((*key, count))
