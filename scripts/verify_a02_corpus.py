"""Measure A02 extraction, OCR, cleaning and chunking without starting a vector store."""

import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "indexer"))

from pipeline.chunk import chunk, count_words, source_words  # noqa: E402
from pipeline.clean import clean  # noqa: E402
from pipeline.config import get_settings  # noqa: E402
from pipeline.extract import extract  # noqa: E402
from pipeline.run import discover  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=ROOT / "corpus/raw")
    parser.add_argument("--out", type=Path, required=True, help="new JSON result file")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out already exists")
    os.environ.update(CORPUS_DIR=str(args.corpus.resolve()), OCR_ENABLED="true",
                      CHUNK_SIZE="400", CHUNK_OVERLAP="50", CHUNK_STRATEGY="structure")
    settings = get_settings()
    files = discover(settings.corpus_dir)
    if not files:
        parser.error("corpus is empty")

    per_document = []
    totals: Counter[str] = Counter()
    started = time.perf_counter()
    for source, version, superseded in files:
        start = time.perf_counter()
        document = clean(extract(str(source), version, superseded, settings))
        pieces = chunk(document, settings.chunk_size, settings.chunk_overlap,
                       strategy=settings.chunk_strategy)
        if not pieces or any(piece.page <= 0 or not piece.section for piece in pieces):
            raise ValueError(f"{source.name}: no usable chunks or missing chunk metadata")
        measures = {
            "chunks": len(pieces), "source_words": source_words(document),
            "stored_words": sum(count_words(piece.text) for piece in pieces),
            "ocr_pages": document.stats.get("ocr_pages", 0),
            "tables": document.stats.get("tables", 0),
        }
        totals.update(measures)
        row = {"source": source.name, "doc_version": version, "superseded": superseded,
               **measures, "seconds": round(time.perf_counter() - start, 3)}
        per_document.append(row)
        print(json.dumps(row), flush=True)
    report = {
        "scope": "real corpus: extraction, Tesseract OCR, cleaning, and chunking before embedding",
        "documents": len(per_document), "elapsed_seconds": round(time.perf_counter() - started, 3),
        "chunk_size": settings.chunk_size, "chunk_overlap": settings.chunk_overlap,
        "amplification": round(totals["stored_words"] / totals["source_words"], 3),
        "summary": dict(totals), "per_document": per_document,
    }
    with args.out.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2)
        output.write("\n")
    print(json.dumps(report["summary"]), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
