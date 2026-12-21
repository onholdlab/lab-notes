Web version: https://onholdlab.com/lab-notes/long-context-recall-2026-12/en/

# In a long conversation, does AI forget requirements the user changed midway?

ONHOLDLAB, 2026-12-03, [繁體中文](README.zh-Hant.md)

## Why

Most of my work is long back-and-forth with Claude, and I often find that a change I asked for midway is missing from what gets built later. I wanted to know where it goes wrong: is the conversation too long for the model to read back, or does the change get lost when it is summarized or paraphrased? Claude designed, generated, ran and scored this experiment; I supplied the question.

## How it was tested

A script generated a long fake conversation log of about 70–80k characters, hiding 5–7 user change requests (colors, font sizes, button labels, corner radius) at different positions among unrelated filler. The final message asked the model to produce a settings file from the log, and a script checked whether each request was applied. Predictions for every round were written and committed to git before running.

There were three rounds:

- Rounds 1–2: Haiku, Sonnet and Opus read the full log.
- Round 3: harder tasks, plus a version where Opus or Sonnet first summarized the log and the model worked from the summary.

## Results

- Rounds 1–2: 24 runs, 108 checks, nothing lost.
- Round 3: 1 of 168 checks lost. In that one, Haiku remembered the request but didn't come up with a new name itself.
- Most of my predictions were wrong: I expected the middle of long logs to lose the most, and Haiku to lose 20–60%. Neither happened.

The real problem showed up elsewhere. **Summaries changed the tone**: the original line was "I think orange might be better", and 5 of 6 summaries wrote "change to orange". Hesitation turned into a decision.

## What this does and doesn't show

At this length and with these tasks, length alone didn't make requirements disappear. The thing worth guarding against is paraphrasing "maybe" into "decided".

But the tasks were easy, as a review pointed out:

- Some messages nudged the model to look back.
- The output format listed every field.
- Two requirements ended at their original values.

Each condition also ran only 1–3 times, and this didn't simulate real multi-turn work or automatic context compression.

## What's public and what isn't

`files/` holds the predictions for all three rounds, the round-3 prompts, the scoring scripts and the scores (in Chinese).

The filler text was drawn from my private work notes, so the generator, the logs, the summaries and the model outputs are not public. Paths like `library/…` in the prediction files point to that private repo.

Cost: about 7.5M tokens across three rounds, using Claude subscription sub-agents rather than the API.
