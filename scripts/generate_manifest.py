#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regenerate extraction report and manifest from canonical artifacts."""

import os
import sys


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.extraction.legal_parser import LegalParser  # noqa: E402
from src.extraction.pdf_extractor import PDFExtractor  # noqa: E402
from src.extraction.pipeline import ExtractionPipeline  # noqa: E402
from src.extraction.qcvn_parser import QCVNParser  # noqa: E402
from src.extraction.reconciliation import generate_extraction_metadata  # noqa: E402
from src.extraction.text_normalizer import TextNormalizer  # noqa: E402


if __name__ == "__main__":
    report = generate_extraction_metadata(
        ROOT_DIR,
        pipeline_version=ExtractionPipeline.VERSION,
        parser_versions={
            "legal_parser": LegalParser.VERSION,
            "qcvn_parser": QCVNParser.VERSION,
            "pdf_extractor": PDFExtractor.EXTRACTOR_VERSION,
            "text_normalizer": TextNormalizer.VERSION,
        },
    )
    totals = report["dataset_totals"]
    print(
        "Generated report and manifest from canonical outputs: "
        f"{totals['legal_provision_records']} legal provisions, "
        f"{totals['qcvn_nodes']} QCVN nodes, "
        f"{totals['appendix_nodes']} appendix nodes."
    )
