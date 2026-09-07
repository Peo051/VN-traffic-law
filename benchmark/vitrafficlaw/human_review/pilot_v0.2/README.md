# ViTrafficLawBench Pilot v0.2 — frozen review package

This is a frozen, fresh, blinded 25-case package for real human review.
Reviewer forms expose only opaque IDs, scenario text, event date, and v0.2
instructions. The sample must not be changed after freeze. The completed
first-pass exports are stored as immutable evidence under
`raw_annotations/R01` and `raw_annotations/R02`; they are not adjudicated.

The mutable working areas `annotations/R01` and `annotations/R02` remain empty.
Raw first-pass evidence is normalized only into the derived diagnostic layer;
Internal mapping is not reviewer-facing.

The freeze manifest and validation record are in `pilot_freeze_manifest.json`
and `metadata/vitrafficlaw_pilot_v0_2_freeze_validation.json`. Import and
diagnostic integrity reports are under `integrity/` and `diagnostic/`.
