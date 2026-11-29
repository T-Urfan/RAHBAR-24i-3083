from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import chromadb
import pytest

from pipeline.config import get_settings
from pipeline.ragops import lexical_vectors, run, shadow
from pipeline.store import pointer_name


def test_lexical_pin_is_deterministic_and_separate_from_model_serving() -> None:
    a, b = lexical_vectors(["policy lending", "Policy lending"])
    assert len(a) == 512 and a == b
    assert sum(value * value for value in a) == pytest.approx(1)


def test_invalid_paths_and_lexical_serving_alias_are_refused(tmp_path: Path) -> None:
    incoming, state = tmp_path / "incoming", tmp_path / "state"
    incoming.mkdir()
    manifest = tmp_path / "manifest.json"
    manifest.write_text('[{"path":"../outside.md"}]', encoding="utf-8")
    with pytest.raises(ValueError, match="audit-"):
        run(manifest, incoming, state, get_settings(), lexical=True, verify_only=True)
    diagnostic = replace(get_settings(), collection="audit-test")
    result = run(manifest, incoming, state, diagnostic, lexical=True, verify_only=True)
    assert result["documents"][0]["status"] == "QUARANTINED"
    assert "escapes" in result["documents"][0]["reasons"][0]
    assert "quarantine_object" not in result["documents"][0]


def test_native_store_retains_on_rejected_replacement_and_zero_after_delete(tmp_path: Path
                                                                          ) -> None:
    from chromadb.config import is_thin_client
    if is_thin_client:
        pytest.skip("optional real chromadb==1.0.12 Windows engine is not installed")
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    settings = replace(get_settings(), collection="audit-unit")
    source, state = tmp_path / "source", tmp_path / "state"
    source.mkdir()
    document, manifest = source / "rule.md", tmp_path / "manifest.json"

    def feed(body: str, version: str) -> dict:
        data = body.encode()
        document.write_bytes(data)
        manifest.write_text(json.dumps([{"document_id": "rule", "path": "rule.md",
                                         "title": "rule", "version": version, "pages": 1,
                                         "sha256": hashlib.sha256(data).hexdigest()}]))
        return run(manifest, source, state, settings, lexical=True, client=client)

    first = feed("The university climbing club meets each Saturday in the tall building.",
                 "2026-10")
    bad = feed("The university climbing club now meets on a different campus each Thursday.",
               "2026-09")
    assert bad["status"] == "UNCHANGED"
    assert bad["retained_previous"] == ["rule"]
    assert bad["collection"] == first["collection"]
    manifest.write_text("[]", encoding="utf-8")
    empty = run(manifest, source, state, settings, lexical=True, client=client)
    assert empty["active_counts"] == {"rule": 0}
    pointer = client.get_collection(pointer_name(settings.collection), embedding_function=None)
    assert pointer.metadata["active"] == empty["collection"]
    assert client.get_collection(empty["collection"], embedding_function=None).count() == 0
    duplicate = shadow(first["collection"], state, replace(settings, collection="audit-shadow"),
                       client)
    assert client.get_collection(duplicate, embedding_function=None).count() == 1
