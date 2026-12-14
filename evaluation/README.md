## Final Automated Pipeline Evaluation

### Evaluation methodology

The AI Waiter pipeline was evaluated using bilingual customer queries and multi-turn conversations covering:

- Semantic search and menu recommendations.
- Category, price, calorie and ingredient filtering.
- Dietary restrictions and ingredient exclusions.
- Sorting and fallback behavior.
- Conversation context and constraint retention.
- Multilingual interactions.
- Session isolation.

The evaluation uses deterministic automated metrics without LLM-as-a-Judge.

### Single-turn evaluation

The dataset contains 60 customer queries: 30 English and 30 Arabic.

| Metric | Result |
|---|---:|
| Execution success | 100% (60/60) |
| Parsing accuracy | 98.15% (53/54) |
| Retrieval constraint accuracy | 89.80% (44/49) |
| Basic response validation | 95.00% (57/60) |
| Average response time | 12.67 seconds |

### Multi-turn conversation evaluation

The dataset contains 10 conversation scenarios and 27 conversation turns.

| Metric | Result |
|---|---:|
| Execution success | 100% (27/27) |
| Parsing accuracy | 88.00% (22/25) |
| Retrieval constraint accuracy | 87.50% (21/24) |
| Basic response validation | 96.15% (25/26) |
| Session consistency | 100% (27/27) |
| Average response time | 8.56 seconds |

Cases without applicable checks are excluded from the corresponding accuracy calculations.

### Unit testing

All 48 unit tests passed, covering conversation memory and reusable evaluation metrics.

### Identified weaknesses

- Occasional ingredient exclusion parsing failures.
- Numeric fallback may return items outside the customer's original limits.
- Context and constraint retention can degrade when switching between Arabic and English.
- Incomplete ingredient information limits reliable dietary recommendations.
- Basic language validation may misclassify Arabic responses containing English menu item names.

### Evaluation limitations

Automated response validation measures basic properties such as language and nonempty responses. It does not fully measure factual correctness, naturalness, recommendation relevance or customer satisfaction.

The single-turn response score was recorded before improving the Arabic language validation heuristic.

These results establish a baseline for future pipeline improvements and customer personalization.

### Running the evaluation

Run the unit tests:

```bash
python -m unittest tests.test_memory tests.test_metrics -v
```

Run the single-turn pipeline evaluation:

```bash
python -m evaluation.evaluate_pipeline
```

Resume an interrupted evaluation:

```bash
python -m evaluation.evaluate_pipeline --resume
```

Run the conversation evaluation:

```bash
python -m evaluation.evaluate_conversation --evaluate
```

Evaluation datasets are stored in `evaluation/datasets/`, and generated reports are stored in `evaluation/results/`.

Unit tests do not require external API calls. Full pipeline and conversation evaluations require configured external services and are subject to API rate limits.

## Evaluation File Guide

### Evaluation scripts

| File | Purpose |
|---|---|
| `evaluate_pipeline.py` | End-to-end evaluation of parsing, retrieval and response generation. |
| `evaluate_conversation.py` | Evaluation of multi-turn conversations, memory and session isolation. |
| `metrics.py` | Shared deterministic evaluation metrics. |
| `compare_models.py` | Comparison of LLM query parsing performance. |
| `evaluate_generation.py` | Independent response generation evaluation using fixed retrieval results and manual quality assessment. |
| `prepare_generation_cases.py` | Preparation of fixed retrieval results for generation evaluation. |

### Datasets

| File | Purpose |
|---|---|
| `customer_queries.json` | 60 baseline bilingual queries and two additional robustness cases. |
| `conversations.json` | Multi-turn conversation scenarios. |
| `search_cases.py` | Search cases used to prepare generation evaluation data. |
| `generation_cases.json` | Fixed queries and retrieval results for independent generation evaluation. |

### Unit tests

| File | Purpose |
|---|---|
| `tests/test_memory.py` | Tests memory functionality and session management. |
| `tests/test_metrics.py` | Tests the correctness of automated evaluation metrics. |

### Reusable experiments

Compare parsing models:

```bash
python -m evaluation.compare_models
```

Prepare generation evaluation data:

```bash
python -m evaluation.prepare_generation_cases
```

Evaluate a new generation prompt version:

```bash
python -m evaluation.evaluate_generation --version v7
```

These experiments require external services and should only be run when needed.

### Historical results

The `results/` directory preserves previous parsing, generation, conversation and end-to-end evaluation reports for comparison and reproducibility.

The reported baseline scores are based on the original 60 customer queries. The two additional robustness cases have not yet been evaluated.