import os
import pytest
from src.extraction.source_resolver import SourceResolver

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_source_resolver_documents():
    resolver = SourceResolver(root_dir)
    doc_ids = resolver.get_all_document_ids()
    assert len(doc_ids) == 11
    assert "LAW_35_2024" in doc_ids
    assert "LAW_36_2024" in doc_ids
    assert "LAW_112_2025" in doc_ids
    assert "QCVN_41_2024_BGTVT" in doc_ids

def test_law_36_multi_file_pages():
    resolver = SourceResolver(root_dir)
    tasks = resolver.resolve_pages("LAW_36_2024")
    assert len(tasks) > 0

    # Ensure two distinct files are resolved with continuous logical_page numbers
    files = {t["source_file"] for t in tasks}
    assert len(files) == 2
    assert "raw/laws/36-2024-qh15.pdf" in files
    assert "raw/laws/36-2024-qh15_tiep.pdf" in files

    # Verify page sequence is continuous 1..N
    log_pages = [t["logical_page"] for t in tasks]
    assert log_pages == list(range(1, len(tasks) + 1))
