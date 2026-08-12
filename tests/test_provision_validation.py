import os
import pytest
from scripts.validate_provisions import validate_provisions

def test_validate_provisions_runner():
    # Will return True once extract_provisions.py has generated legal_provisions.jsonl
    provisions_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "normalized", "legal_provisions.jsonl")
    if os.path.exists(provisions_path):
        assert validate_provisions() is True
