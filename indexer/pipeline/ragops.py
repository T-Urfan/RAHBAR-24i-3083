"""A03 verification and incremental ingestion on top of the A02 index writer."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sqlite3
import uuid
from collections import Counter
from contextlib import closing
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, TypeGuard

import httpx

from .chunk import chunk
from .clean import clean
from .config import IndexerSettings, get_settings
from .embed import document_input, embed
from .extract import ExtractionError, extract
from .models import Chunk, Document
from .store import IndexBuild, activate, get_client, pointer_name

LEXICAL_MODEL = "rahbar-lexical-audit-v1"
TOKENS = re.compile(r"\b[\w'-]+\b", re.UNICODE)
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
SHA256 = re.compile(r"^[a-f0-9]{64}$")
MONTH = re.compile(r"^\d{4}-\d{2}$")


def lexical_vectors(texts: list[str]) -> list[list[float]]:
    """Deterministic token hashing for Windows diagnostics, never an Ollama substitute."""
    rows = []
    for text in texts:
        vector = [0.0] * 512
        for term, count in Counter(TOKENS.findall(text.casefold())).items():
            slot = int.from_bytes(hashlib.sha256(term.encode()).digest()[:4], "big") % 512
            vector[slot] += 1 + math.log(count)
        norm = math.sqrt(sum(value * value for value in vector))
        rows.append([value / norm for value in vector] if norm else vector)
    return rows


def _cosine(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left or not all(map(math.isfinite, left + right)):
        raise ValueError("invalid vector dimensions or values")
    denominator = math.sqrt(sum(x * x for x in left) * sum(x * x for x in right))
    return sum(a * b for a, b in zip(left, right)) / denominator if denominator else 0.0


def _long_path(path: Path) -> Path:
    if os.name != "nt":
        return path
    absolute = str(path.absolute())
    if absolute.startswith("\\\\?\\"):
        return path
    if absolute.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + absolute[2:])
    return Path("\\\\?\\" + absolute)


def save_json(path: Path, value: Any) -> None:
    path = _long_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)
                             + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _retain(folder: Path, digest: str, source: Path, data: bytes) -> str:
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{digest}{source.suffix.lower()}"
    if not target.exists():
        temporary = folder / f".{uuid.uuid4().hex}.tmp"
        try:
            temporary.write_bytes(data)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise ValueError(f"recorded object is corrupt: {target}")
    return target.name


def _quarantine(state: Path, source: Path, digest: str, staged: Path) -> str:
    folder = state / "quarantine"
    folder.mkdir(exist_ok=True)
    target = folder / f"{digest}{source.suffix.lower()}"
    if not target.exists():
        staged.replace(target)
    if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise ValueError(f"quarantine object failed verification: {target}")
    return target.name


def _contained(root: Path, value: Any) -> Path:
    if not isinstance(value, str) or not value.strip() or Path(value).is_absolute():
        raise ValueError("path must be relative to the incoming directory")
    path = (root / value).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError("path escapes the incoming directory")
    return path


def _valid_date(value: Any) -> TypeGuard[str]:
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value + "-01" if MONTH.fullmatch(value) else value) is not None
    except ValueError:
        return False


def _version(value: str) -> str:
    return value + "-01" if MONTH.fullmatch(value) else value


@dataclass(frozen=True)
class Record:
    document_id: str
    source: str
    title: str
    version: str
    pages: int
    sha256: str
    archive: str
    check_vector: list[float]


def _report_row(index: int, row: dict[str, Any]) -> dict[str, Any]:
    return {"row": index, "document_id": row.get("document_id"), "path": row.get("path"),
            "checks": {k: "NOT_EVALUATED" for k in
                       ("quality", "completeness", "recency", "exact", "semantic")},
            "reasons": []}


def verify(rows: list[dict[str, Any]], incoming: Path, state: Path, settings: IndexerSettings,
           previous: dict[str, Record], stage: Path, *, lexical: bool, threshold: float
           ) -> tuple[dict[str, Record], dict[str, Document], list[dict[str, Any]]]:
    records: dict[str, Record] = {}
    documents: dict[str, Document] = {}
    evidence: list[dict[str, Any]] = []
    ids = Counter(row.get("document_id") for row in rows
                  if isinstance(row.get("document_id"), str))
    for index, row in enumerate(rows, 1):
        detail = _report_row(index, row)
        evidence.append(detail)
        checks = detail["checks"]
        reasons = detail["reasons"]
        data = None
        path = None
        digest = None
        staged = None
        document = None
        identity = row.get("document_id")
        old = previous.get(identity) if isinstance(identity, str) else None
        version = row.get("version")
        title = row.get("title")
        pages = row.get("pages")
        try:
            path = _contained(incoming, row.get("path"))
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            detail['sha256'] = digest
            staging = stage / str(index)
            staging.mkdir()
            staged = staging / path.name
            staged.write_bytes(data)
            if path.suffix.lower() == ".pdf" and (
                    not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF")):
                raise ExtractionError("invalid PDF header or missing EOF")
            document = extract(str(staged), str(version or ''), False, settings)
            for page in document.pages:
                surface = page.text.strip()
                readable = sum(char.isalnum() for char in surface)
                corrupt = sum(char == "\ufffd" or
                              (ord(char) < 32 and char not in "\t\r\n") for char in surface)
                if (readable < 12 or readable / max(len(surface), 1) < .35
                        or corrupt / max(len(surface), 1) > .02):
                    raise ExtractionError(f"page {page.page}: empty or garbled text")
            if not document.pages:
                raise ExtractionError("document has no pages")
            checks["quality"] = "PASS"
        except (OSError, ExtractionError, ValueError) as exc:
            checks["quality"] = "FAIL"
            reasons.append(str(exc))
        if (not isinstance(identity, str) or not ID.fullmatch(identity)
                or ids[identity] != 1 or not isinstance(title, str) or not title.strip()
                or not _valid_date(version) or type(pages) is not int or pages < 1
                or not isinstance(row.get("sha256"), str)
                or not SHA256.fullmatch(row["sha256"]) or row["sha256"] != digest
                or document is None or pages != len(document.pages)):
            checks["completeness"] = "FAIL"
            reasons.append("requires a unique ID, title, ISO version, matching SHA-256 and page count")
        else:
            checks["completeness"] = "PASS"
        if not _valid_date(version):
            checks["recency"] = "FAIL"
            reasons.append("missing or invalid version")
        elif old and (digest, version) != (old.sha256, old.version) and (
                _version(version) <= _version(old.version)):
            checks["recency"] = "FAIL"
            reasons.append(f"version must be newer than {old.version}")
        else:
            checks["recency"] = "PASS"
        exact = next((item.document_id for item in records.values() if item.sha256 == digest), None)
        checks["exact"] = "FAIL" if exact else "PASS" if digest else "NOT_EVALUATED"
        if exact:
            reasons.append(f"exact duplicate of {exact}")
        if not reasons and path and data is not None and document and digest:
            assert isinstance(identity, str) and isinstance(title, str)
            assert isinstance(version, str) and isinstance(pages, int)
            # The previous collection's check vector can be reused for the same bytes.
            if old and old.sha256 == digest and old.check_vector:
                vector = old.check_vector
                detail["dedupe_embedding"] = "reused"
            else:
                # Retain both ends of long policies within the embedder's context budget.
                body = " ".join(" ".join(page.text.split()) for page in document.pages)
                sample = body if len(body) <= 4800 else body[:3200] + " " + body[-1600:]
                vector = lexical_vectors([sample])[0] if lexical else embed([sample], settings)[0]
                detail["dedupe_embedding"] = "computed"
            closest = max(((_cosine(vector, item.check_vector), item.document_id)
                           for item in records.values()), default=(0.0, None))
            detail["closest_document"] = closest[1]
            detail["similarity"] = round(closest[0], 6)
            checks["semantic"] = "FAIL" if closest[1] and closest[0] >= threshold else "PASS"
            if checks["semantic"] == "FAIL":
                reasons.append(f"near duplicate of {closest[1]}")
            else:
                archive = _retain(state / "archive", digest, path, data)
                records[identity] = Record(identity, path.name, title, version, pages,
                                           digest, archive, vector)
                documents[identity] = document
        if reasons:
            detail["status"] = "QUARANTINED"
            if path and staged and staged.is_file() and digest:
                detail['quarantine_object'] = _quarantine(state, path, digest, staged)
        else:
            detail["status"] = "ACCEPTED"
    return records, documents, evidence


def _prior(client: Any, settings: IndexerSettings, state: Path, profile: dict[str, Any]
           ) -> tuple[Any, str | None, dict[str, Record], bool]:
    names = {getattr(entry, "name", entry) for entry in client.list_collections()}
    name = pointer_name(settings.collection)
    if name not in names:
        return None, None, {}, False
    active = (client.get_collection(name, embedding_function=None).metadata or {}).get("active")
    if not active:
        return None, None, {}, False
    path = state / "snapshots" / f"{active}.json"
    if not path.exists():
        raise ValueError(f"active collection {active} has no A03 snapshot; use a separate base name")
    prior = json.loads(path.read_text(encoding="utf-8"))
    if prior["collection"] != active:
        raise ValueError("snapshot does not match the active pointer")
    same_profile = prior["profile"] == profile
    records = {k: Record(**v) for k, v in prior["documents"].items()}
    # Recency still applies after a profile change. Only vectors must be recalculated.
    if (prior['profile']['embed_model'], prior['profile'].get('embed_digest')) != (
            profile['embed_model'], profile.get('embed_digest')):
        records = {k: replace(v, check_vector=[]) for k, v in records.items()}
    return client.get_collection(active, embedding_function=None), active, records, same_profile


def _counts(collection: Any, document_ids: set[str]) -> dict[str, int]:
    return {key: len(collection.get(where={"document_id": key}, include=[])["ids"])
            for key in sorted(document_ids)}


def _reuse(collection: Any, key: str) -> tuple[list[Chunk], list[list[float]]]:
    data = collection.get(where={"document_id": key}, include=["documents", "metadatas",
                                                                  "embeddings"])
    pieces = []
    for chunk_id, body, meta in zip(data["ids"], data["documents"], data["metadatas"], strict=True):
        extra = {k: v for k, v in meta.items()
                 if k not in {"source", "section", "page", "doc_version", "superseded"}}
        pieces.append(Chunk(chunk_id, body, meta["source"], meta["section"], meta["page"],
                            meta["doc_version"], meta["superseded"], extra))
    vectors = data["embeddings"]
    if not pieces or vectors is None:
        raise ValueError(f"missing reusable chunks or embeddings for {key}")
    return pieces, [list(map(float, vector)) for vector in vectors]


def run(manifest: Path, incoming: Path, state: Path, settings: IndexerSettings, *,
        lexical: bool = False, client: Any = None, verify_only: bool = False,
        threshold: float = .94) -> dict[str, Any]:
    incoming, state = incoming.resolve(), state.resolve()
    if incoming.is_relative_to(state) or state.is_relative_to(incoming):
        raise ValueError("incoming and state must be disjoint directories")
    if not 0 < threshold <= 1:
        raise ValueError("duplicate threshold must belong to (0, 1]")
    if lexical and not settings.collection.startswith("audit-"):
        raise ValueError("lexical runs require an audit- collection, separate from model serving")
    rows = json.loads(_long_path(manifest).read_text(encoding='utf-8-sig'))
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("manifest must be a JSON array of document objects")
    # Accepted documents take precedence over new uploads during uniqueness checks.
    state = _long_path(state)
    state.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(state / "writer.sqlite3", timeout=0)) as lock, lock:
        lock.execute("BEGIN EXCLUSIVE")
        with TemporaryDirectory(dir=state, prefix='staging-') as temporary:
            return _run(rows, incoming, state, settings, lexical, client, verify_only, threshold,
                        Path(temporary))


def model_digest(settings: IndexerSettings) -> str:
    with httpx.Client(timeout=10, trust_env=False) as http:
        response = http.get(f"{settings.ollama_url.rstrip('/')}/api/tags")
        response.raise_for_status()
        for model in response.json().get('models', []):
            if model.get('name') in {settings.embed_model, f'{settings.embed_model}:latest'}:
                digest = model.get('digest')
                if isinstance(digest, str) and SHA256.fullmatch(digest):
                    return digest
    raise ValueError(f'Ollama embedding model unavailable: {settings.embed_model}')


def _run(rows: list[dict[str, Any]], incoming: Path, state: Path, settings: IndexerSettings,
         lexical: bool, client: Any, verify_only: bool, threshold: float,
         stage: Path) -> dict[str, Any]:
    model = LEXICAL_MODEL if lexical else settings.embed_model
    profile = {**{k: asdict(settings)[k] for k in (
        "chunk_size", "chunk_overlap", "chunk_strategy", "ocr_enabled", "ocr_lang",
        "ocr_dpi", "min_text_chars")}, "embed_model": model, "pipeline_revision": 1}
    timestamp = datetime.now(timezone.utc)
    report: dict[str, Any] = {"created": timestamp.isoformat(), "profile": profile,
                              "semantic_threshold": threshold, "status": "FAIL"}
    path = state / "reports" / f"{timestamp:%Y%m%dT%H%M%S%fZ}-{uuid.uuid4().hex[:8]}.json"
    report['report_file'] = path.relative_to(state).as_posix()
    build = None
    try:
        profile['embed_digest'] = LEXICAL_MODEL if lexical else model_digest(settings)
        if verify_only:
            report["documents"] = verify(rows, incoming, state, settings, {}, stage, lexical=lexical,
                                         threshold=threshold)[2]
            report["status"] = "VERIFIED_ONLY"
            return report
        client = client if client is not None else get_client(settings)
        old, active, previous, same_profile = _prior(client, settings, state, profile)
        rows = sorted(rows, key=lambda row: (
            str(row.get("document_id")) not in previous, str(row.get("document_id"))))
        current, documents, evidence = verify(rows, incoming, state, settings, previous, stage,
                                              lexical=lexical, threshold=threshold)
        report["documents"] = evidence
        # A rejected replacement must not silently remove a previously valid document.
        retained = {str(row["document_id"]) for row in evidence
                    if row["status"] == "QUARANTINED" and str(row["document_id"]) in previous}
        for key in sorted(retained - current.keys()):
            current[key] = previous[key]
        keys = set(previous) | set(current)
        unchanged = {key for key, item in current.items()
                     if same_profile and item == previous.get(key)}
        report.update(previous_collection=active, collection=active,
                      added=sorted(current.keys() - previous.keys()),
                      deleted=sorted(previous.keys() - current.keys()),
                      changed=sorted((current.keys() & previous.keys()) - unchanged),
                      unchanged=sorted(unchanged), retained_previous=sorted(retained),
                      embedded_chunks={key: 0 for key in sorted(keys)},
                      previous_counts=_counts(old, keys) if old else {})
        if not current and old is None:
            raise ValueError('refusing to initialize an index without accepted documents')
        report['archived_versions'] = [
            {'document_id': key, 'version': item.version, 'sha256': item.sha256,
             'object': item.archive, 'superseded': True}
            for key, item in previous.items() if key not in current or current[key] != item
            if key not in current or current[key].sha256 != item.sha256
        ]
        if set(current) == unchanged == set(previous):
            report.update(status="UNCHANGED", active_counts=_counts(old, keys))
            return report
        build = IndexBuild(client, settings, model,
                           extra_metadata={'ragops': True, 'profile_revision': 1})
        if not current:
            build.create_empty(int(old.metadata['dimension']))
        for key, record in current.items():
            if key in unchanged:
                pieces, vectors = _reuse(old, key)
                build.add(pieces, vectors)
                continue
            if key not in documents:
                archived = state / "archive" / record.archive
                if hashlib.sha256(archived.read_bytes()).hexdigest() != record.sha256:
                    raise ValueError(f"archived payload failed SHA-256 for {key}")
                document = extract(str(archived), record.version, False, settings)
                document.source = record.source
                for page in document.pages:
                    page.source = record.source
                if not record.check_vector:
                    raise ValueError("resubmit valid metadata before changing a rejected model pin")
            else:
                document = documents[key]
            pieces = chunk(clean(document), settings.chunk_size, settings.chunk_overlap,
                           strategy=settings.chunk_strategy)
            if not pieces:
                raise ValueError(f"{key} produced no chunks")
            for piece in pieces:
                piece.id = hashlib.sha256(f"{key}:{piece.id}".encode()).hexdigest()
                piece.extra.update(document_id=key, content_sha256=record.sha256,
                                   title=record.title)
            for start in range(0, len(pieces), settings.embed_batch_size):
                batch = pieces[start:start + settings.embed_batch_size]
                inputs = [document_input(piece.section, piece.text) for piece in batch]
                vectors = lexical_vectors(inputs) if lexical else embed(inputs, settings)
                build.add(batch, vectors)
                report["embedded_chunks"][key] += len(batch)
        content = {'profile': profile, 'documents': {
            key: asdict(item) for key, item in current.items()}}
        identity = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
        build.finalize({'documents': len(current), 'index_fingerprint': identity,
                        'embed_digest': profile['embed_digest']})
        counts = _counts(build.collection, keys)
        if sum(counts.values()) != build.written or any(
                (counts[key] > 0) != (key in current) for key in keys):
            raise ValueError("staged counts do not match the authoritative manifest")
        if not lexical and model_digest(settings) != profile['embed_digest']:
            raise ValueError('Ollama model changed during ingestion')
        save_json(state / 'snapshots' / f'{build.name}.json',
                  {**content, 'collection': build.name, 'index_fingerprint': identity})
        activation = activate(build, allow_empty=True, collect_old=False)
        report.update(status="PUBLISHED", collection=activation.active,
                      index_version=activation.index_version, active_counts=counts)
        return report
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
        if build is not None:
            build.discard()
        raise
    finally:
        save_json(path, report)


def shadow(source: str, state: Path, settings: IndexerSettings, client: Any) -> str:
    """Copy a verified immutable snapshot to another collection without re-embedding."""
    state = _long_path(state.resolve())
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,62}", source):
        raise ValueError("invalid source collection name")
    with closing(sqlite3.connect(state / "writer.sqlite3", timeout=0)) as lock, lock:
        lock.execute("BEGIN EXCLUSIVE")
        snapshot = json.loads((state / "snapshots" / f"{source}.json").read_text(encoding="utf-8"))
        original = client.get_collection(source, embedding_function=None)
        if (source.startswith(f"{settings.collection}-v") or not original.count()
                or snapshot["index_fingerprint"] != original.metadata["index_fingerprint"]):
            raise ValueError("shadow needs a separate base and a nonempty verified snapshot")
        build = IndexBuild(client, settings, str(original.metadata["embed_model"]))
        try:
            for key in snapshot["documents"]:
                chunks, vectors = _reuse(original, key)
                build.add(chunks, vectors)
            if original.count() != build.written:
                raise ValueError("shadow chunks differ from the verified collection")
            build.finalize({k: original.metadata[k] for k in
                            ("index_fingerprint", "embed_digest", "documents", "ragops")})
            save_json(state / "snapshots" / f"{build.name}.json",
                      {**snapshot, "collection": build.name})
            return activate(build, collect_old=False).active
        except BaseException:
            build.discard()
            raise


def archived_input(state: Path, collection: str, key: str, incoming: Path,
                   output: Path, version: str) -> None:
    """Emit an exact archived payload and its manifest row with a new release version."""
    if not (re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,62}", collection)
            and ID.fullmatch(key) and _valid_date(version)):
        raise ValueError("invalid archive identity or release version")
    state = _long_path(state.resolve())
    snapshot = json.loads((state / 'snapshots' / f'{collection}.json').read_text(encoding='utf-8'))
    record = Record(**snapshot["documents"][key])
    if _version(version) <= _version(record.version):
        raise ValueError("restore must use a new, later version")
    saved = state / "archive" / record.archive
    data = saved.read_bytes()
    if hashlib.sha256(data).hexdigest() != record.sha256:
        raise ValueError("archived bytes fail their SHA-256")
    path = _contained(incoming.resolve(), record.source)
    if output.exists():
        raise FileExistsError(output)
    with _long_path(path).open('xb') as stream:
        stream.write(data)
    save_json(output, {"document_id": key, "path": path.name, "title": record.title,
                       "pages": record.pages, "version": version, "sha256": record.sha256})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--incoming", type=Path)
    parser.add_argument("--shadow-from")
    parser.add_argument("--restore-from")
    parser.add_argument("--document-id")
    parser.add_argument("--restore-version")
    parser.add_argument("--restore-row", type=Path)
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--lexical", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--duplicate-threshold", default=.94, type=float)
    parser.add_argument("--local-chroma", type=Path)
    args = parser.parse_args()
    if args.restore_from:
        if not all((args.incoming, args.document_id, args.restore_version, args.restore_row)):
            parser.error("restoration needs an incoming directory, document id, version and row file")
        archived_input(args.state, args.restore_from, args.document_id, args.incoming,
                       args.restore_row, args.restore_version)
        return 0
    if not args.shadow_from and not (args.manifest and args.incoming):
        parser.error("ingestion needs a manifest and incoming directory")
    settings = get_settings()
    client = None
    if args.local_chroma:
        import chromadb
        client = chromadb.PersistentClient(path=str(args.local_chroma))
    if args.shadow_from:
        print(shadow(args.shadow_from, args.state, settings, client or get_client(settings)))
        return 0
    result = run(args.manifest, args.incoming, args.state, settings, lexical=args.lexical,
                 client=client, verify_only=args.verify_only, threshold=args.duplicate_threshold)
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
