Web version: https://onholdlab.com/lab-notes/llm-review-methods-2026-12/en/

# Do three "make the model review better" methods beat plain prompting at the same model and budget?

ONHOLDLAB, 2026-12-20

[繁體中文](README.zh-Hant.md) | Interactive page: [site/index.html](site/index.html) (viewable online once GitHub Pages is on)

This repo documents a finished experiment. It compares three methods we came up with ourselves for making a model better at reviewing documents against the simplest baseline, "just ask directly", using the same model and the same number of calls.

The result is negative. None of the three methods (Question bank QB, Association library AL, Assertion scrutiny AS) caught more known problems than asking directly. This is not "comparable performance": under the thresholds fixed in advance, no method showed any gain. Details are under Results. The limits, which make the claim quite narrow, are under Limits. Please read them together.

## What question this asks

The author wanted to know whether three ideas actually help:

- **Question bank (QB):** build a large bank of "questions to ask when reviewing a document", and for each document pick a few and hand them to the model.
- **Association library (AL):** build a library of "when you see this term, also think about that", and hand the model the associations triggered by terms that appear in the document.
- **Assertion scrutiny (AS):** flag sentences that state things too firmly, and have the model ask of each one "can this really be stated so firmly?". The same idea has a second use: when writing a prompt, avoid forceful wording such as "must", "always", "absolutely". The two uses are tested separately (AS and DM).

A prose description of these methods can't be compared: "review with a question bank" has many possible implementations, and the outcome depends on which one you write. So each method was first turned into an executable spec, then compared. Before running anything, we also had to decide what to compare against, what to measure, and what counts as a "win".

There are two kinds of baseline. One is plain direct prompting (D). The other is "just spend the same budget on more samples": if three direct calls merged together already beat a method, the method isn't needed. A fixed checklist is also needed as a baseline, because if the bank only works by giving the model a list of things to check, a hard-coded list should work just as well.

## Turning the methods into executable specs

All specs are in [`specs/methods.py`](specs/methods.py). Prompts are fixed verbatim, and question, association and sentence selection is done by code, not by judgment.

| Code | Name | What it does |
|---|---|---|
| D | Direct | The document and a request to find problems, nothing else |
| DM | Direct (assertive prompt) | Same as D, but the prompt uses forceful wording ("must", "always", "absolutely"); tests "write prompts with fewer assertions" |
| FCG | Fixed checklist (generic) | The same 8 generic check questions for every document |
| FCD | Fixed checklist (by doc type) | The same 8 questions for every document of one type (the first 6 questions of that type in the bank plus 2 generic ones); ignores document content |
| QB | Question bank | [`specs/bank.tsv`](specs/bank.tsv) holds 192 questions; code picks 8 by trigger-word hits in the document plus a bonus for matching type, at most 2 per trigger category. QB2 and QB3 are the second and third sets, picked after excluding the previous one |
| AL | Association library | [`specs/library.tsv`](specs/library.tsv) holds 109 terms; terms found in the document trigger up to 8 associations |
| AS | Assertion scrutiny | Code flags sentences using 51 assertion patterns (at most 15 sentences) and asks the model to question each: "can this really be stated so firmly, what is the evidence, what is a counterexample?" |

A few design choices keep the comparison fair:

- Every method has the same output cap: at most 8 items, each pointing to 1 or 2 sentence IDs.
- FCD uses the same bank as QB, just without looking at the document. Only if QB beats FCD can we say that picking questions by document content helps; if QB only beat D, the gain could come from simply handing over a checklist.
- **Budget 1:** one call. **Budget 3:** three calls merged by code (items that share sentences are merged, ranked by how many of the three calls mentioned them, top 8 kept). QB has two variants at budget 3: the same question set run three times (QB x3), or three complementary sets run once each (QB complementary).

## How it was measured

**Test set.** 36 documents of 25+ sentences, each hiding 6 known problems, 216 in total. Problems fall into three types, two per document per type:

- T1: visible from inside the document (contradictions, wrong arithmetic or units, a conclusion that doesn't match the document's own data).
- T2: needs outside knowledge (electronics specs, statistics and experiment design, game design, programming and systems basics that are stable knowledge).
- T3: omissions or wrong framing (missing control group, "not found" written as "does not exist", scope of the conclusion overstated).

Documents and answer keys were written by AI agents following [`testset/BRIEF.md`](testset/BRIEF.md). Round 1 has 12 documents (files starting with A and B), written by two agents, Opus for A and Sonnet for B. Round 2 has 24 documents (C and D), written through the API by Opus 5.5 (C) and Sonnet 5.5 (D). The authoring agents had not seen the method specs. The public version of the test set replaces one game title with a fictional one ("Dice Inn" in the Chinese file, 擲骰小館); the model saw the original title when it answered.

**Models under test.** Haiku 5.5 through the Anthropic API, temperature 1.0, 1500 max output tokens, extended thinking off, no system prompt. Per document: D 6 runs, DM 3, FCG 3, FCD 6, QB 6, QB2 3, QB3 3, AL 6, AS 6, which is 42 runs, or 1,512 across 36 documents. Budget-3 scores are assembled from these single runs. Sonnet 5.5 (no thinking first) was run on the same 36 documents as a replication: 576 runs.

**Scoring.** All by code ([`harness/score.py`](harness/score.py)). An output item "hits" a known problem when both hold: the sentence IDs it points to include the problem's sentence, and its explanation contains at least one of that problem's keywords (keywords were written beforehand by the authoring agent). Catch rate is hits divided by 6, averaged over runs within a document, then over documents. Comparisons are paired by document, with a 10,000-sample bootstrap over documents for a 95% interval on the difference.

**Decision rules fixed in advance** (registered in [`PLAN.md`](PLAN.md); later changes are listed in [`AMENDMENTS.md`](AMENDMENTS.md)):

- Method M **wins** against X: difference >= +5 percentage points and the interval's lower bound > 0.
- M is **not better than** X: the interval's upper bound < +5 points.
- Anything else is **undetermined**: the sample is too small to conclude.

With 12 documents the interval is about 13 points wide, so most comparisons would be undetermined. A rule to add documents was therefore also fixed in advance: if half or more of the main comparisons are undetermined, add new documents from fresh authoring agents. In round 1, 5 of the 10 main comparisons were undetermined, so round 2 added 24 documents. This means the data were analysed twice. A simulation with fake data (all methods equally capable), 60 runs, falsely produced a "win" in 4.6% of single comparisons, and 0 of 180 for five-wins-at-once.

## Results

### Budget 1 and budget 3

Haiku 5.5, 36 documents, 216 known problems. "Non-chained" at budget 3 is merge method v2; "chained" is the registered v1. See below.

| Method | Budget 1 | Budget 3 (non-chained, v2) | Budget 3 (chained, v1, as registered) |
|---|---:|---:|---:|
| Direct (D) | **76.4%** | **80.5%** | 70.3% |
| Fixed checklist, generic (FCG) | 74.7% | 79.6% | 66.2% |
| Fixed checklist, by doc type (FCD) | 73.5% | 79.6% | 67.2% |
| Question bank (QB) | 74.5% | 80.3% | 66.8% |
| Question bank, complementary (QB+QB2+QB3) | n/a | 79.1% | 62.9% |
| Association library (AL) | 74.3% | 79.4% | 67.0% |
| Assertion scrutiny (AS) | 74.6% | 79.3% | 67.9% |
| Assertive prompt (DM) | 74.2% | n/a | n/a |

The three methods against the strongest baselines (direct, and more samples):

| Comparison (difference, 95% interval) | Budget 1, vs D | Budget 3 (v2), vs D x3 |
|---|---|---|
| QB | -1.9 (-4.4 to +0.5) | -0.2 (-3.4 to +3.0) |
| AL | -2.1 (-5.0 to +0.9) | -1.1 (-4.6 to +2.5) |
| AS | -1.8 (-4.0 to +0.5) | -1.2 (-3.9 to +1.6) |

Every upper bound is below +5, so under the pre-registered rule each one is "not better than". Every point estimate is negative; nothing here suggests any method is stronger than asking directly. Against the fixed checklists (FCG, FCD) the picture is the same: all 6 budget-1 comparisons are "not better than", and so are the budget-3 (v2) comparisons of QB, QB complementary, AL and AS against FCD x3. The full tables are in [`results/results-round2.md`](results/results-round2.md). One exception should be stated plainly: using the registered chained merge (v1), AS x3 against FCD x3 is +0.7 (-3.9 to +5.3), which is "undetermined", not "not better than".

### The budget-3 merge method was changed

The registered chained merge (items that overlap get merged, and merging can chain on indefinitely) made D x3 score only 70.3%, lower than a single D run (76.4%). That is a spec error: it made three runs worse than one, so the "just sample more" baseline wasn't done properly. It was replaced by a non-chained merge (`score.aggregate_v2`): each item is compared only with the first item of each group, and a group takes at most one item per run. This change was made after seeing the first 12 documents (AMENDMENTS item 6). The v2 numbers on those 12 documents count as exploratory; the v2 numbers on the new 24 documents were specified in advance. Both versions are reported above. Under both merge methods, none of the three methods beat direct prompting.

### Sampling more

D x3 (v2) against a single D run is +4.1 percentage points, interval +2.3 to +5.8. Two things are true at once: the interval is entirely above 0; but the difference does not reach the +5 threshold fixed in advance, so by the rule it is "undetermined". It cannot be written up as a "win" or as "confirmed useful".

### Writing prompts with fewer assertions (DM)

This is the only comparison that was ever a "win". On the first 12 documents, D against DM was +9.3 (+2.3 to +16.2), a win. On the new 24 it did not replicate: -1.4 (-4.6 to +2.0). On all 36 combined it is +2.2 (-1.4 to +5.9), undetermined. The first-round win is most likely chance.

### Sonnet 5.5

36 documents, 576 runs, no thinking first:

| Method | Catch rate | Against D (95% interval) |
|---|---:|---|
| Direct (D) | 89.0% | n/a |
| DM | 88.7% | D vs DM +0.4 (-3.6 to +4.2) |
| Fixed checklist, generic (FCG) | 84.7% | n/a |
| Question bank (QB) | 85.5% | -3.5 (-6.6 to -0.5) |
| Association library (AL) | 88.0% | -1.1 (-4.0 to +2.0) |
| Assertion scrutiny (AS) | 78.1% | -11.0 (-18.8 to -4.3) |

Direct prompting is highest for Sonnet too. AS is partly low because outputs were cut off by the 2,000-token cap: 25 of 108 runs were truncated. Excluding the truncated runs, the methods differ from direct by -2.5 to +0.1, so none is better.

### How reliable the scoring is

We sampled 80 items whose position matched a known problem and had Sonnet 5.5 judge, without knowing which method produced them, whether the explanation really described that problem. Of items the keyword rule called a hit, 78% were judged to be the same problem; of items the keyword rule called a miss, 28% were actually the same problem. Weighted by population, agreement is 77%, below the 85% fixed in advance. Every conclusion above should therefore be treated as provisional.

We also report position-only catch rates (ignoring keywords): direct 82.3% is still highest, with question bank 79.3%, association library 80.9% and assertion scrutiny 80.6%. The two scoring methods agree in direction.

### A side check on a real document

Separately, we looked at the successive revisions of a real proposal document (2,185 sentences). Sentences containing assertion words were rewritten in the next version 11.5% of the time, versus 10.8% for other sentences; controlling for sentence length and comparing within the same pair of versions, the difference is +0.3 percentage points (p = 0.42). There is no sign that assertive sentences get revised more often. This is not part of the main experiment, only a side check; the proposal itself is not public, so the underlying files are not in this repo.

### Cost

Haiku API usage was about 2.80M input and 1.33M output tokens, Sonnet about 1.05M and 0.64M, and test-set authoring about 0.04M and 0.18M. The whole experiment cost an estimated 25 USD in API fees. Average tokens per call (input / output): D 1640 / 846, QB 1924 / 886, AL 2018 / 871, AS 1719 / 921.

## Limits

What this result supports is narrow, and each point below narrows it further:

- **The documents were written by AI agents, not taken from real users.** The types and positions of the 6 problems were chosen by the authoring agents; real documents may have a different mix.
- **The test authors, the bank author and the library author are all Claude, with similar knowledge distributions.** This should favour QB and AL, and they still did not do better; but a bank from a different source might behave differently.
- **Only Haiku 5.5 and Sonnet 5.5 were tested, both without thinking.** Larger models, thinking enabled, and local models were not tested.
- **Only "review a document and catch known problems" was tested.** Output quality, ideation, and whether players come back were not. Because the problems are planted, we also did not measure finding real problems the answer key doesn't list. Two known problems were never caught by any method in any run (C01-P3, C12-P6).
- **Each method has only one way of being specified.** Bank of 192 questions, library of 109 terms, 8 questions or 8 associations per call: only this scale was tested. Giving only 2 questions, a larger bank, letting the model pick its own questions, or pairing with code-based verification were not tested. A different specification might give different results.
- **Scoring agreement is only 77% (below the registered 85%).** The conclusions are provisional; the position-only scoring agrees in direction but does not check whether the explanation is correct.
- **The budget-3 merge was changed after seeing the first 12 documents**, and two rounds of analysis were run (the second under the pre-registered add-documents rule). Both are recorded in AMENDMENTS.
- **Parse failures.** In round 1, 8 outputs could not be parsed, and DM's 2 of 36 (5.6%) exceeded the registered 5% threshold, so the parser was fixed after seeing results (applied to all methods equally, AMENDMENTS item 5).

"Not better than" means: at this scale, with this model and these documents, a gain of 5 percentage points or more is ruled out. It does not rule out gains smaller than 5 points, and says nothing about other tasks.

## Using it

**What you can reuse directly:**

- [`specs/methods.py`](specs/methods.py): complete specs for the three methods and four baselines. `build_prompt(arm, doc, bank, lib)` returns the prompt for a method given a document. `select_qb`, `select_al` and `select_as` pick questions, associations and sentences, and can be plugged into your own pipeline separately.
- [`specs/bank.tsv`](specs/bank.tsv): the 192-question review bank, each with trigger category, domain and trigger words.
- [`specs/library.tsv`](specs/library.tsv): the 109-term association library.
- [`harness/score.py`](harness/score.py): output parsing, hit judgement, both merge methods, bootstrap intervals. It also works with your own documents and answer keys; see `testset/keys/` for the key format.
- [`testset/`](testset/) and [`testset2/`](testset2/): the 36 documents (`docs/`) and answer keys (`keys/`).

**Re-running:** you need your own Anthropic API key, stored in a file. It is read from the file and is not printed or written to any output.

```
python3 harness/run_api.py --keyfile PATH_TO_KEYFILE --plan main --model claude-haiku-5-5
python3 harness/extend.py --keyfile PATH_TO_KEYFILE --steps haiku,sonnet
python3 harness/report2.py
```

- Scoring needs `pip install opencc-python-reimplemented` (Simplified-to-Traditional conversion). Without it `score.py` runs without error, but explanations written in Simplified Chinese miss the Traditional keywords and the numbers come out slightly lower (e.g. Direct 76.2% instead of 76.4%). With it installed, running `report2.py` on the raw outputs in `outputs/` reproduces `results-round2.md` byte for byte (checked before publishing).
- `run_api.py` first runs 4 calls as a check and stops the whole batch if answers can't be parsed, so it doesn't burn budget.
- The scripts in `harness/` follow the layout used in the experiment: documents are in `testset/` (round 1, 12 documents) and `testset2/` (round 2, 24 documents), and outputs go to `out/`, `out2/` and `out_sonnet/`. `run_api.py` runs round 1; `extend.py` runs round 2 and the Sonnet check.
- The raw model outputs are in [`outputs/`](outputs/) (.tgz). Unpack them back into `out/`, `out2/` and `out_sonnet/` and `harness/report2.py` recomputes every number without re-running anything.
- A full re-run costs roughly 25 USD in API fees, depending on current prices. Haiku 5.5 turns on adaptive thinking by default; to match this experiment, add `thinking: {"type": "disabled"}` to the request, as `run_api.py` does (AMENDMENTS item 4).

**Layout:**

| Path | Contents |
|---|---|
| `PLAN.md` | Pre-registration |
| `AMENDMENTS.md` | Changes after registration, and why |
| `specs/` | Method specs, question bank, association library |
| `harness/` | API runner, scoring, report generation |
| `testset/`, `testset2/` | Round 1 (12 documents, A and B) and round 2 (24 documents, C and D) with answer keys and the authoring brief |
| `results/` | `RESULT.md` (summary, Chinese), `results-round2.md`, `results-round2.json` |
| `validation_sample.json`, `judge_out/` | The 80 sampled items for the scoring check and Sonnet's judgements |
| `site/` | Source of the interactive page (`index.html`, `data.json`) |
| `outputs/` | Raw model outputs |
