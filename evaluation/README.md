# AI Waiter System — Evaluation Report

## 1. Overview

The AI Waiter System is a conversational restaurant menu assistant based on Retrieval-Augmented Generation (RAG).

The system consists of four main components:

- LLM-based query parsing and reformulation.
- Semantic, structured, and hybrid menu retrieval with fallback mechanisms.
- LLM-based response generation.
- Session-based conversation memory with persistent dietary constraints.

The evaluation focuses on accuracy, relevance, constraint handling, factual grounding, conversation continuity, and response latency.

## 2. Query Parsing Evaluation

### Methodology

Two models were evaluated using the same customer queries and expected structured outputs:

- `openai/gpt-oss-20b`
- `openai/gpt-oss-120b`

The evaluation covered category identification, semantic query reformulation, price and calorie constraints, ingredient inclusion and exclusion, popularity filtering, and sorting.

### Model Comparison

| Metric | GPT-OSS 20B | GPT-OSS 120B |
|---|---:|---:|
| Exact matches | 21/27 | 24/27 |
| Exact match rate | 77.78% | 88.89% |
| Ingredient exclusion F1 | 81.48% | 95.35% |

GPT-OSS 120B was selected for query parsing because it demonstrated better constraint extraction and structured output reliability.

Following further prompt improvements, the parser achieved 41 exact matches out of 42 English test cases (97.62%).

## 3. Retrieval Evaluation

The retrieval component supports:

- Semantic search.
- Structured filtering.
- Hybrid search.
- Numeric margin relaxation.
- Nearest-result retrieval.
- Progressive relaxation of selected non-critical constraints.

Ingredient exclusions are preserved during retrieval fallback.

### Results

| Metric | Result |
|---|---:|
| Parsing and retrieval executions | 42/42 |
| Exact parsing matches | 41/42 |
| Expected fallback behavior | 14/14 |

Fallback behavior was manually inspected to verify that the system returned relevant alternatives when exact matches were unavailable.

These results measure execution and expected fallback behavior rather than comprehensive retrieval relevance accuracy.

## 4. Response Generation Evaluation

### Methodology

To evaluate response generation independently of query parsing and retrieval, retrieval outputs were generated once and saved as fixed test contexts.

Three generation prompt versions were compared using the same 10 selected test cases and the GPT-OSS 20B model.

The test cases covered:

- Multiple semantic requirements.
- Ingredient grounding.
- Dietary restrictions.
- Ambiguous requests and greetings.
- Numeric fallback.
- Nearest alternatives.
- Ingredient relaxation.
- Combined fallback.

Responses were manually assessed using the following scoring scale:

| Score | Meaning |
|---|---|
| 2 | Satisfactory response |
| 1 | Partially satisfactory response |
| 0 | Unsatisfactory response |

### Prompt Comparison

| Metric | V4 | V5 | V6 |
|---|---:|---:|---:|
| Successful executions | 10/10 | 10/10 | 10/10 |
| Manual quality score | 12/20 | 14/20 | 17/20 |
| Quality percentage | 60% | 70% | 85% |
| Average generation time | 6.78s | 12.49s | 7.64s |
| Single-turn prompt characters | 13,687 | 14,647 | 11,034 |
| Memory-enabled prompt characters | 17,194 | 18,040 | 13,042 |

### Prompt Engineering Techniques

The generation prompt was improved using:

- Explicit task instructions and priorities.
- Structured input context.
- Few-shot examples.
- Positive and negative examples.
- Factual grounding instructions.
- Constraint-aware fallback instructions.
- Dietary safety instructions.
- Structured JSON output for conversation memory.
- Final response self-validation.

### Final Prompt Selection

V6 was selected because it achieved the highest preliminary response quality score while reducing prompt length and observed latency compared with V5.

Compared with V5, V6 achieved:

- A 15-percentage-point improvement in manual quality score.
- A 24.7% reduction in single-turn prompt characters.
- A 27.7% reduction in memory-enabled prompt characters.
- A 38.8% reduction in observed average generation latency.

Prompt character counts are not equivalent to token counts.

## 5. Conversation Memory Evaluation

### Memory Architecture

The conversation memory implementation uses SQLite to maintain:

- Unique session identifiers.
- Recent conversation history.
- A cumulative conversation summary.
- Persistent dietary constraints.

The system retains the three most recent conversation turns and a rolling summary. Sessions expire after 30 minutes of inactivity.

Persistent dietary constraints are stored separately and reapplied during retrieval.

### Test Scenarios

Four conversations containing 16 total turns were evaluated.

| Scenario | Successful executions | Manual quality score | Average response time |
|---|---:|---:|---:|
| Context and constraint retention | 5/5 | 9/10 | 3.83s |
| Fallback and constraint updates | 3/3 | 5/6 | 6.29s |
| Persistent dietary memory | 5/5 | 5/10 | 7.35s |
| Multilingual conversation | 3/3 | 5/6 | 3.88s |
| **Overall** | **16/16** | **24/32 (75%)** | **5.44s** |

### Observed Behavior

The system successfully demonstrated:

- Session continuity across all tested turns.
- Reference resolution for follow-up questions.
- Budget updates.
- Category switching.
- Persistent dietary constraint retention.
- Arabic and English language switching.
- Conversation summary updates.

All 13 dairy-related ingredient exclusions were retained across the five turns of the persistent dietary memory test.

However, persistent constraint retention does not guarantee that generated responses consistently communicate dietary uncertainty correctly.

## 6. Final System Configuration

| Component | Selected configuration |
|---|---|
| Query parsing model | GPT-OSS 120B |
| Response generation model | GPT-OSS 20B |
| Generation prompt | V6 |
| Generation temperature | 0.0 |
| Generation reasoning effort | Low |
| Retrieval | Semantic, structured, and hybrid search |
| Conversation storage | SQLite |
| Recent history | Three conversation turns |
| Session inactivity timeout | 30 minutes |

## 7. Reproducing the Evaluation

Run the following commands from the repository root.

### Model comparison

```bash
python -m tests.compare_models
```

### Full pipeline evaluation

```bash
python -m tests.test_full_pipeline
```

### Prepare fixed generation contexts

```bash
python -m tests.prepare_generation_cases
```

### Generation evaluation

```bash
python -m tests.test_generation --version v6 --cases 5 12 16 23 27 28 29 35 41 42
```

The active generation prompt must correspond to the version being evaluated. The version argument labels the results; it does not automatically switch prompts.

### Conversation evaluation

```bash
python -m tests.test_conversation --evaluate
```

## 8. Known Limitations

- Menu ingredient information may be incomplete.
- The absence of an ingredient from a menu record does not establish its actual absence from a dish.
- The generation model occasionally produces unsupported dietary claims despite explicit safety instructions.
- Some follow-up queries lose previously established temporary constraints.
- Occasional duplicate recommendations and incorrect dish-name translations remain.
- Generation and conversation quality scores are based on preliminary manual evaluation using limited test sets.
- API rate limits prevented complete generation coverage in some full pipeline experiments.
- Response latency varies across requests and API conditions.
- Prompt-based self-validation does not guarantee factual correctness or dietary safety.

Before production deployment, verified ingredient information and deterministic dietary safety safeguards are required.

## 9. Conclusion

The evaluation demonstrates that the system can interpret customer requests, retrieve relevant menu items, handle unsuccessful exact searches, generate grounded recommendations, and maintain conversation context.

The final configuration was selected through model comparison, iterative prompt engineering, controlled generation experiments, and conversation testing.

GPT-OSS 120B was selected for query parsing, while GPT-OSS 20B with the V6 generation prompt was selected for response generation.

The system is a functional prototype with promising evaluation results and documented reliability limitations.