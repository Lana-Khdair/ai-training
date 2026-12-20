# Servio — Evaluation Framework

## 1. Evaluation Methodology

The Servio chatbot is evaluated using bilingual customer queries and multi-turn conversations covering:

- Semantic search and menu recommendations.
- Category, price, calorie, and ingredient filtering.
- Dietary restrictions and ingredient exclusions.
- Sorting and fallback behavior.
- Conversation context and constraint retention.
- Multilingual interactions.
- Session isolation.

The framework uses deterministic, rule-based evaluation without LLM-as-a-Judge. Each pipeline stage is evaluated independently to identify errors and measure system reliability.

## 2. Single-Turn Pipeline Evaluation

The baseline evaluation covers 60 customer queries: 30 English and 30 Arabic.

### Evaluation Results

| Stage | Metric | Result |
|---|---|---:|
| Execution | Execution Success | 100% (60/60) |
| Parsing | Query Accuracy | 98.15% (53/54) |
| Parsing | Ingredient Extraction Precision | 100.00% |
| Parsing | Ingredient Extraction Recall | 98.73% |
| Parsing | Ingredient Extraction F1-score | 99.36% |
| Retrieval | Rule-Based Retrieval Accuracy | 89.80% (44/49) |
| Response Generation | Basic Response Validation | 95.00% (57/60) |
| Performance | Average Response Time | 12.66 seconds |
| Performance | P50 Latency | 11.45 seconds |
| Performance | P95 Latency | 24.83 seconds |
| Performance | Minimum Response Time | 1.08 seconds |
| Performance | Maximum Response Time | 25.05 seconds |

### Ingredient Extraction Evaluation

Precision, recall, and F1-score are calculated using the explicitly specified expected and actual values of the `include_ingredients` and `exclude_ingredients` fields.

| Metric | Value |
|---|---:|
| Evaluated Ingredient Fields | 21 |
| True Positives | 78 |
| False Positives | 0 |
| False Negatives | 1 |

The reported precision, recall, and F1-score are micro-averaged across evaluated ingredient fields. They measure ingredient extraction performance rather than overall query parsing performance.

Fields without explicit expected ingredient values are excluded.

## 3. Multi-Turn Conversation Evaluation

The conversation dataset contains 10 conversation scenarios and 27 evaluated conversation turns, including a new-session probe.

### Evaluation Results

| Metric | Result |
|---|---:|
| Execution Success | 100% (27/27) |
| Parsing Accuracy | 88.00% (22/25) |
| Rule-Based Retrieval Accuracy | 87.50% (21/24) |
| Basic Response Validation | 96.15% (25/26) |
| Context Retention Accuracy | 82.35% (14/17 fields) |
| Session Consistency | 100% (27/27) |
| Average Response Time | 8.56 seconds |

Context retention accuracy measures whether expected unchanged constraints are correctly preserved across consecutive conversation turns.

It evaluates category, price, calorie, and ingredient constraints when applicable. It does not measure every aspect of conversational understanding.

Cases without applicable checks are excluded from the corresponding accuracy calculations.

## 4. Evaluation Metrics

| Metric | Description |
|---|---|
| Parsing Accuracy | Percentage of evaluated queries that satisfy all expected parsing checks. |
| Precision | Proportion of extracted ingredients that are correct within the evaluated fields. |
| Recall | Proportion of expected ingredients that are correctly extracted. |
| F1-score | Harmonic mean of precision and recall. |
| Retrieval Accuracy | Percentage of retrieval cases that satisfy applicable constraint, sorting, fallback, result availability, and search mode checks. |
| Basic Response Validation | Percentage of responses satisfying automated language and nonempty response checks. |
| Context Retention Accuracy | Percentage of expected unchanged constraints correctly retained across consecutive conversation turns. |
| Session Consistency | Percentage of turns satisfying the expected session continuity or new-session behavior. |
| Average Latency | Mean end-to-end response time. |
| P50 Latency | Median end-to-end response time. |
| P95 Latency | Response time at the 95th percentile. |

## 5. Offline Evaluation

The framework supports offline evaluation using previously saved pipeline and conversation results.

Additional metrics can be calculated without executing the chatbot again or making external LLM API calls.

The offline evaluation includes:

- Parsing accuracy.
- Ingredient extraction precision, recall, and F1-score.
- Retrieval accuracy.
- Basic response validation.
- Context retention accuracy.
- Average, minimum, and maximum response times.
- P50 and P95 latency.

Run the offline evaluation:

```bash
python -m evaluation.evaluate_saved_results
```

The aggregated results are saved to:

`evaluation/results/evaluation_summary.json`

## 6. Unit Testing

All 53 unit tests passed, covering:

- Query parsing evaluation.
- Ingredient extraction evaluation.
- Precision, recall, and F1-score calculations.
- Retrieval constraints.
- Sorting and fallback behavior.
- Response validation.
- Context retention evaluation.
- Latency calculations.
- Conversation memory.
- Session management and isolation.

Run the unit tests:

```bash
python -m unittest tests.test_memory tests.test_metrics -v
```

Unit tests do not require external API calls.

## 7. Identified Weaknesses

- Occasional ingredient exclusion parsing failures.
- Numeric fallback may return items outside the customer's original limits when constraints are relaxed.
- Context and constraint retention may degrade when switching between Arabic and English.
- Incomplete ingredient information limits reliable dietary recommendations.
- Basic language validation may misclassify Arabic responses containing English menu item names.
- End-to-end response latency varies across customer queries.

## 8. Evaluation Limitations

The current evaluation framework measures system behavior against predefined expected outputs and deterministic validation rules.

The following limitations remain:

- Ingredient extraction precision and recall are limited to explicitly evaluated ingredient fields.
- Retrieval evaluation primarily measures constraint satisfaction and expected retrieval behavior rather than complete semantic relevance.
- Retrieval Precision@K and Recall@K are not currently calculated because complete relevance annotations are not available.
- Automated response validation measures basic properties such as language and nonempty responses.
- Response faithfulness, factual correctness, naturalness, and answer relevance are not comprehensively evaluated by the automated metrics.
- Context retention accuracy measures explicitly expected unchanged constraints rather than all conversational capabilities.
- Token consumption and API cost are not included in the current end-to-end evaluation summary.
- Evaluation dataset size and API rate limits restrict the extent of testing.

The single-turn response score was recorded before improving the Arabic language validation heuristic.

These results establish a baseline for future evaluation, pipeline improvements, and customer personalization.

## 9. Running the Evaluation

### Single-Turn Pipeline Evaluation

```bash
python -m evaluation.evaluate_pipeline
```

Evaluate a limited number of queries:

```bash
python -m evaluation.evaluate_pipeline --limit 5
```

Resume an interrupted evaluation:

```bash
python -m evaluation.evaluate_pipeline --resume
```

### Multi-Turn Conversation Evaluation

```bash
python -m evaluation.evaluate_conversation --evaluate
```

Evaluate a specific conversation:

```bash
python -m evaluation.evaluate_conversation --conversation 1
```

### Interactive Conversation Testing

```bash
python -m evaluation.evaluate_conversation
```

Available commands:

- `exit`: Exit the interactive session.
- `new`: Start a new conversation.
- `memory`: Display the current conversation memory.

### Offline Evaluation

```bash
python -m evaluation.evaluate_saved_results
```

### Unit Tests

```bash
python -m unittest tests.test_memory tests.test_metrics -v
```

Full pipeline and conversation evaluations require configured external services and are subject to API rate limits. Offline evaluation and unit tests do not require LLM API calls.

## 10. Evaluation File Guide

### Evaluation Scripts

| File | Purpose |
|---|---|
| `evaluate_pipeline.py` | End-to-end evaluation of query parsing, retrieval, response generation, and response time. |
| `evaluate_conversation.py` | Evaluation of multi-turn conversations, memory, and session consistency. |
| `evaluate_saved_results.py` | Offline calculation and aggregation of metrics using previously saved evaluation results. |
| `metrics.py` | Shared deterministic evaluation metrics and statistical calculations. |
| `compare_models.py` | Comparison of LLM query parsing performance. |
| `evaluate_generation.py` | Independent response generation evaluation using fixed retrieval results and manual assessment fields. |
| `prepare_generation_cases.py` | Preparation of fixed retrieval results for independent generation evaluation. |

### Datasets

| File | Purpose |
|---|---|
| `datasets/customer_queries.json` | 60 baseline bilingual customer queries and two additional robustness cases. |
| `datasets/conversations.json` | Multi-turn conversation scenarios and expected behavior. |
| `datasets/search_cases.py` | Search cases used to prepare generation evaluation data. |
| `datasets/generation_cases.json` | Fixed queries and retrieval results for independent response generation evaluation. |

### Evaluation Results

| File or Directory | Purpose |
|---|---|
| `results/pipeline/pipeline_results.json` | Saved end-to-end single-turn evaluation results. |
| `results/conversation/conversation_results.json` | Saved multi-turn conversation evaluation results. |
| `results/parsing/` | Historical query parsing and model comparison results. |
| `results/generation/` | Historical response generation experiments. |
| `results/evaluation_summary.json` | Aggregated automated metrics calculated through offline evaluation. |

### Unit Tests

| File | Purpose |
|---|---|
| `tests/test_memory.py` | Tests conversation memory functionality and session management. |
| `tests/test_metrics.py` | Tests the correctness of deterministic evaluation metrics. |

## 11. Reusable Experiments

### Compare Parsing Models

```bash
python -m evaluation.compare_models
```

### Prepare Generation Evaluation Data

```bash
python -m evaluation.prepare_generation_cases
```

### Evaluate a New Generation Prompt Version

```bash
python -m evaluation.evaluate_generation --version v7
```

These experiments require external services and should only be executed when needed.

## 12. Historical Results and Reproducibility

The `results/` directory preserves previous parsing, generation, conversation, and end-to-end evaluation reports for comparison and reproducibility.

The reported baseline scores are based on the original 60 customer queries. The two additional robustness cases covering typo handling and prompt injection have not yet been included in the saved baseline results.

The additional metrics were calculated offline using existing results without rerunning the chatbot.