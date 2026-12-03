# DataPilot Evaluation Suite

This directory contains the known-answer evaluation dataset for DataPilot
(Prompts 32–33 — Phase 7: Reliability, caching and evaluation).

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
├── run_evaluation.py  # Independent verification runner (structure + recompute)
├── evaluation_runner.py  # Pipeline execution runner (Prompt 33)
├── compute_answers.py  # Answer computation script (used to generate fixtures)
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

## Runners

### Independent verification runner (`run_evaluation.py`)

Validates case structure and independently recomputes a subset of answers
using DuckDB to confirm expected values are correct:

```bash
cd evaluation
python run_evaluation.py
```

This performs:
1. **Structure validation** — every case has required fields and valid values
2. **Independent recomputation** — a subset of answers is recomputed with DuckDB and compared to stored expected values

### Pipeline execution runner (`evaluation_runner.py`)

Runs the full analysis pipeline against all 45 cases and produces a summary
report. Supports two modes:

```bash
# Mocked mode (deterministic, no Gemini API key or Docker required)
cd evaluation
python evaluation_runner.py --mode mocked

# Integration mode (real Gemini provider + Docker sandbox)
python evaluation_runner.py --mode integration
```

Results are written to `evaluation/results/summary.json` and per-case raw
outputs to `evaluation/results/raw/`.

## Data Sensitivity

All datasets are synthetic and contain no real personal, financial,
medical, or confidential information. Column names and values are
fictional (e.g., "Widgets", "Doohickeys", "Alice Chen").

## Known limitations

- Mocked mode uses mock planner/sandbox/verification services; it does not exercise real Gemini or Docker.
- Integration mode requires `GEMINI_API_KEY` and a running Docker daemon.
- Expected answers were computed independently with DuckDB; they are fixtures, not live pipeline outputs.
