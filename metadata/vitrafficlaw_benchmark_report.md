# ViTrafficLawBench v0.1 Diagnostic Benchmark Audit Report

## 1. Summary Metrics
- **Audit status**: `PASS`
- **Total cases**: 950
- **Generated candidates (Layer A)**: 876
- **Source-derived Gold (Layer B)**: 74
- **Human-reviewed Gold (Layer C)**: 0 (no human review started)
- **Review queue**: 0

## 2. Status Distribution
| Status | Count | Percentage |
| :--- | ---: | ---: |
| `no_violation` | 153 | 16.11% |
| `violation` | 752 | 79.16% |
| `insufficient_facts` | 42 | 4.42% |
| `multiple_violations` | 3 | 0.32% |

## 3. Ontology and Category Coverage
- **Concept coverage**: 44/44 (100.0%)
- Category counts are reported per concept; exceptions are explicit and no claim is made that every concept has every category.

## 4. Family Coverage (additive primary-family assignment)
| Family | Concepts | Total Cases | Source Gold | Diagnostics |
| :--- | ---: | ---: | ---: | ---: |
| `safety_equipment` | 6 | 154 | 11 | 154 |
| `driver_documents` | 3 | 60 | 3 | 60 |
| `alcohol_and_substances` | 2 | 54 | 6 | 54 |
| `lane_and_direction` | 4 | 79 | 4 | 79 |
| `speed` | 3 | 107 | 24 | 107 |
| `intersection_and_right_of_way` | 4 | 76 | 4 | 76 |
| `overtaking` | 2 | 38 | 2 | 38 |
| `pedestrian_and_crossing` | 2 | 38 | 2 | 38 |
| `special_maneuvers` | 8 | 152 | 8 | 152 |
| `stopping_and_parking` | 2 | 40 | 2 | 40 |
| `vehicle_condition` | 2 | 38 | 2 | 38 |
| `driver_distraction` | 1 | 19 | 1 | 19 |
| `vehicle_documents` | 1 | 19 | 1 | 19 |
| `road_sign_compliance` | 2 | 38 | 2 | 38 |
| `traffic_signal` | 2 | 38 | 2 | 38 |

## 5. Actor and Vehicle Coverage
- **Actors**: {'driver': 861, 'motorcycle_rider': 70, 'pedestrian': 19}
- **Vehicles**: {'car': 417, 'motorcycle': 279, 'moped': 235, 'not_applicable': 19}
- Pedestrian cases are audited separately from vehicle context; `not_applicable` is valid for a pedestrian-only concept.

## 6. Legal Semantic Audits
- **Car speed Tier 3**: PASS (20 < excess <= 35 => 6m–8m, 4 points, Art. 6(6)(a), point source Art. 6(16)(b))
- **Child restraint citation**: PASS (NĐ168 point m; NĐ238 effective 2026-08-15)
- **Source Gold provenance**: PASS (74 audited)
- **Legacy document-reference scan**: PASS

## 7. Diagnostics and Arithmetic
- **Diagnostic subsets**: PASS
- **Arithmetic reconciliation**: PASS
- **Readiness**: `True` (audit override `False`; final frozen `False`)