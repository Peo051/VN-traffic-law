# ViTrafficLawBench pilot v0.1-diagnostic raw evidence

This directory freezes the first diagnostic human-review evidence import.

R01 and R02 each supplied 25 structured records for the same pilot case
IDs. The pilot uncovered methodological issues; the raw files are
preserved byte-for-byte and are not normalized,
compared for agreement, adjudicated, or promoted to Human Gold in this
phase. R02 has a candidate JSONL file and a separate alternate artifact;
its authoritative version remains unresolved.

Known blockers are documented in `integrity/pilot_integrity_report.md`:
case-ID semantic leakage, semantically incomplete scenarios, schema
normalization, task-scope ambiguity, and legal-source review. The next
phase is Phase 7.3a pilot integrity correction. Phase 8 has not started.
