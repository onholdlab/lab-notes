Web version: https://onholdlab.com/lab-notes/model-paraphrase-review-2026-12/en/

# When turning a user's words into notes, which model is least likely to overstate them?

ONHOLDLAB, 2026-12-10, [繁體中文](README.zh-Hant.md)

## Why

In my workflow, Claude writes what I've said into rules and handoff files, and the next session follows them. Even with Opus, things drift after a rewrite or two: conditions go missing, or my questions get written up as settled decisions. I wanted to know whether switching models helps. Claude designed and ran this; I supplied the question.

## How it was tested

Two things were tested:

- **Review**: 15 cases, each with my original words, the goal, and a paraphrase containing planted errors. The cases split into 6 mechanical, 6 judgment and 3 clean controls. Fable 5.2, Sonnet 5.5 and Opus 5.5 each looked for the errors.
- **Rewrite**: 12 passages of my original words, which each model wrote up as notes, checked for what got dropped or changed.

Another Opus scored everything blind, without knowing which model wrote what. Predictions were written and committed before running. Later I also ran the same review cases through Codex (OpenAI) and scored them blind together.

## Results

**Review** barely separated the models. Fable and Opus caught all 24 planted errors, Codex 23, Sonnet 21. All five got 9/9 on judgment cases, which were too easy to tell anything apart. No error was caught only by Codex, so on this set a different model family didn't cover any Claude blind spot.

**Rewrite** showed a consistent difference. Across 12 passages in two rounds, these are the passages with serious errors, meaning a question written as a decision or words added that weren't in the original:

- Fable: 1
- Opus: 5–6
- Sonnet: 7

On dropped points, Fable and Opus were similar, mostly due to a 150-character limit. None of the three wrote "see original for the rest".

## What this does and doesn't show

In this small sample, Fable was less likely to turn hesitation or questions into decisions. That is the most damaging kind of drift, because later AI sessions act on it. It led me to change the rule: every paraphrase links to the original words and marks questions as "open", whichever model writes it.

The limits are many:

- Only 15 review cases and 12 rewrites.
- The cases were rebuilt from real logs by Claude-family models.
- The judge was also Claude-family and may favor Claude's style.
- The judgment cases hit the ceiling.

## What's public and what isn't

Only the pre-registered predictions (`files/PREDICTION.md`, in Chinese) and this write-up are public.

The cases, answer keys, model outputs and judge records come from my real conversations with AI and include my teacher's research, a team competition entry and other private material, so they aren't published, and outsiders can't rerun this. Paths like `library/…` in the predictions point to my private repo.
