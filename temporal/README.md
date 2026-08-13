# Legal Temporal Graph v0.1

This directory contains source-derived amendment events, half-open legal provision versions, and amendment edges. Existing targets retain an exact Phase 2 V1; added targets begin at their amendment effective date; repeals close the preceding version without creating empty text.

Intervals use `[effective_from, effective_to)` semantics. The resolver returns `not_yet_effective`, `effective`, `repealed`, `not_found`, or `ambiguous`.
