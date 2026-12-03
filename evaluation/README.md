# DataPilot Evaluation Suite

This directory contains the known-answer evaluation dataset for DataPilot
(Prompt 32 — Phase 7: Reliability, caching and evaluation).

## Structure

```
evaluation/
├── datasets/          # Synthetic CSV fixtures (non-sensitive)
│   ├── retail_sales.csv
│   ├── employee_records.csv
│   ├── customer_survey.csv
│   ├── product_inventory.csv
│   └── website_visits.csv
├── cases/             # Evaluation case definitions
│   └── known_answer_cases.json
├── results/           # Evaluation run outputs (generated)
├── run_evaluation.py  # Independent verification runner
└── README.md          # This file
```

## Datasets

Five small, synthetic, non-sensitive CSV datasets:

| Dataset | Rows | Columns | Description |
|---------|------|---------|-------------|
| `retail_sales.csv` | 25 | 6 | Sales transactions with region, product, units, amount, segment |
| `employee_records.csv` | 15 | 7 | HR records with department, salary, hire date, status, rating |
| `customer_survey.csv` | 20 | 6 | Survey responses with age group, satisfaction, department |
| `product_inventory.csv` | 15 | 7 | Product inventory with category, stock, price, supplier |
| `website_visits.csv` | 20 | 5 | Web traffic with page, visitors, source, bounce rate |

## Evaluation Cases

45 known-answer questions covering:

- **Row counts** (EVAL-001, 011, 019, 027, 035)
- **Sums** (EVAL-002, 012, 028, 036)
- **Averages** (EVAL-003, 013, 020, 037)
- **Min/Max** (EVAL-004, 005, 014, 015, 021, 022, 029, 030, 038)
- **Grouping & aggregation** (EVAL-006, 009, 016, 024, 025, 032, 039, 040)
- **Sorting & top-N** (EVAL-007, 017, 033)
- **Filtering** (EVAL-008, 010, 018, 023, 026, 031, 034, 041, 042)
- **Categorical summaries** (EVAL-034, 042)
- **Date grouping** (EVAL-009)
- **Ambiguous questions** (EVAL-043, 044) — should trigger clarification
- **Unanswerable questions** (EVAL-045) — references missing column

Each case specifies: dataset, question, expected intent, expected answer,
expected answer type, verification eligibility, expected clarification or
failure behaviour, and notes.

## Verification

All expected answers were independently computed using DuckDB and verified
by `run_evaluation.py`:

```
python evaluation/run_evaluation.py
```

The runner performs:
1. **Structure validation** — every case has required fields and valid values
2. **Independent recomputation** — a subset of answers is recomputed with
   DuckDB and compared to the stored expected values

All expected answers passed independent verification.

## Usage in Evaluation Runner (Prompt 33)

The evaluation runner (Prompt 33) will:
1. Load each case's dataset into the sandbox
2. Send the question through the full analysis pipeline
3. Compare the actual answer to the expected answer
4. Report correctness, verification outcomes, clarification behaviour,
   failures, timeouts, and retry counts

Results are stored under `evaluation/results/`.

## Data Sensitivity

All datasets are synthetic and contain no real personal, financial,
medical, or confidential information. Column names and values are
fictional (e.g., "Widgets", "Doohickeys", "Alice Chen").
