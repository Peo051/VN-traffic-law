# Guideline v0.3 changelog

`annotation_guideline_v0.2.md` is unchanged. This file maps the methodology
corrections to the v0.2 diagnostic findings; it does not adjudicate them.

| v0.2 finding/IDs | v0.3 correction |
|---|---|
| HR2_0004, HR2_0005, HR2_0021 — scenario asserted “thông tin vật chất cần thiết để kết luận” | Define materiality as a reviewer test tied to directly implicated facts; observational renderer wording no longer asserts materiality. |
| HR2_0006 — scenario stated “chưa phát sinh vi phạm” | Require the exact count/status algorithm; scenarios must not state a legal conclusion. |
| HR2_0013, HR2_0016, HR2_0019, HR2_0020, HR2_0022, HR2_0025 — positive-license/open-world scope issue | Assert only stated licence attributes; unknown points/class trigger insufficiency only when licence compliance is directly raised and outcome-sensitive. |
| HR2_0008, HR2_0009 — location/expressway classification uncertainty | Require explicit source audit and prohibit inference from terminology alone. |
| HR2_0023 — GPLX “không còn hiệu lực” sanction branch | Separate established violation from unresolved/conditional exact fine and preserve all conditional ranges. |
| Pilot v0.2 fine/points disagreements (HR2_0007, HR2_0013, HR2_0017, HR2_0018, HR2_0020, HR2_0023, HR2_0024) | Keep zero/null points distinct; model sanction resolution independently per violation. |
| Pilot v0.2 point-versus-deprivation confusion | Add separate `license_deprivation_months`, `license_suspension`, and `revocation` fields; a deprivation/suspension sanction is never a point deduction. |
| Pilot v0.2 R02 temporal field omission (all 25) | Make temporal applicability an explicit v0.3 field and report its denominator independently. |
