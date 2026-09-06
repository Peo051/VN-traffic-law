# ViTrafficLawBench v0.1 Diagnostic Benchmark Audit Report

## 1. Summary Metrics
- **Total Cases**: 950
- **Generated Candidates (Layer A)**: 876
- **Source-Derived Gold (Layer B)**: 74
- **Human-Reviewed Gold (Layer C)**: 0 *(0 initially, strictly non-fabricated)*
- **Review Queue**: 0

## 2. Status Distribution
| Status | Count | Percentage |
| :--- | :---: | :---: |
| `no_violation` | 143 | 15.05% |
| `violation` | 762 | 80.21% |
| `insufficient_facts` | 42 | 4.42% |
| `multiple_violations` | 3 | 0.32% |

## 3. Ontology Concept Coverage
- **Total Concepts**: 44
- **Covered Concepts**: 44/44 (100.0%)
- **Missing Concepts**: None (100% covered)

## 4. Family Coverage
| Family | Concepts | Total Cases | Source Gold | Diagnostics |
| :--- | :---: | :---: | :---: | :---: |
| `safety_equipment` | 6 | 152 | 10 | 9 |
| `driver_documents` | 3 | 60 | 3 | 3 |
| `alcohol_and_substances` | 2 | 54 | 5 | 4 |
| `lane_and_direction` | 4 | 79 | 4 | 3 |
| `speed` | 3 | 106 | 22 | 16 |
| `intersection_and_right_of_way` | 4 | 76 | 4 | 0 |
| `overtaking` | 2 | 38 | 2 | 0 |
| `pedestrian_and_crossing` | 2 | 38 | 2 | 0 |
| `special_maneuvers` | 8 | 152 | 8 | 0 |
| `stopping_and_parking` | 2 | 40 | 2 | 2 |
| `vehicle_condition` | 2 | 38 | 2 | 0 |
| `driver_distraction` | 1 | 20 | 1 | 1 |
| `vehicle_documents` | 1 | 19 | 1 | 0 |
| `road_sign_compliance` | 2 | 38 | 2 | 0 |
| `traffic_signal` | 2 | 39 | 2 | 1 |

## 5. Diagnostic Subsets
- **Temporal Cases**: 8
- **Threshold Boundary Cases**: 16
- **Missing-Fact Cases (Abstention)**: 42
- **Negative (Non-violation) Cases**: 143
- **Confusion Pairs**: 7
- **Multi-Violation Cases**: 3

## 6. Vehicle Distribution
- `car`: 436
- `motorcycle`: 279
- `moped`: 235