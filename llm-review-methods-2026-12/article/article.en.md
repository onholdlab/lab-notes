# I tested three methods for making AI review documents better. At the same model and budget, none beat just asking.

ONHOLDLAB, 2026-12

## How this started

I run a small game studio and barely write code myself. Most of my proposals, reports, game designs and work rules come out of back-and-forth with AI. Over time, while talking with different AI tools, I settled on three habits I believed made its reviews sharper:

- **Question bank**: on 12-17 I asked Codex whether "an input file with enough questions" would let me get the volume I wanted. The idea: keep a large pool of review questions and hand the model a few each time.
- **Association library**: on 12-19 I proposed a library holding "the definitions of words and which words should trigger associations with which".
- **Fewer assertive sentences**: on 12-15 I noticed that "sentences that assert things firmly usually have logic problems", so the model should challenge overconfident sentences one by one, and prompts should avoid "must" and "always".

For several days I discussed methods like these with Codex, Gemini and Claude. The list kept growing, but none had actually been tested. On the evening of 12-20 I asked Claude whether describing these methods in natural language alone was too imprecise, and told it to keep experimenting until one of four things happened: a really good result, something that truly needed my judgment, confirmation that all the methods fail, or confirmation that one looks genuinely good. How many agents and which models was up to it.

To be clear: the experiment design, code, test material and runs were all done by Claude (Opus 5.5 and Fable 5.2, plus sub-agents on smaller models). I supplied the methods and the research question, and I decided to publish. One more honest note: earlier that same day, a different Claude session reviewing my recent discussions had recommended pausing method research, because the frameworks were growing faster than the validation. I ran this anyway, because without a proper test there was no real reason to stop.

## Setting it up so I couldn't fool myself

A method described in words can't be tested, because "use a question bank" can be implemented many ways. So first each method became a fixed, runnable spec, with question selection and prompt wording frozen verbatim.

There were three kinds of opponent: plain prompting (just ask it to find problems), the same budget spent on plain prompting three times with merged answers, and a fixed checklist. The checklist separates "picking questions to fit the document" from "simply getting a checklist".

The test set was 36 AI-written documents in areas close to my own work: sensor project proposals, game balance designs, experiment plans, agent work rules. Each had 6 planted problems, 216 in total. The agents that wrote them never saw the method specs. In the public version, one real game title was replaced with a fictional one.

Before seeing any result, the decision rule was written down and committed to git: a method wins only with a gain of at least 5 percentage points and a 95% interval above zero.

## What actually happened during the run

It didn't go straight to plan. All of this is logged in AMENDMENTS:

- The cloud environment couldn't reach the API, so the runs happened on my Windows PC.
- On the first run, Haiku thought by default and used its whole output budget on thinking. The 4-question preflight check caught the empty answers and stopped the batch, and it was rerun with thinking turned off.
- The original merge rule for "ask three times" was wrong: three merged runs scored worse than one. This was found and fixed after seeing the first 12 documents, and numbers under both rules are reported.
- Most comparisons on the first 12 documents were inconclusive, so 24 new documents were added, as the pre-written rule required.

Cost: about US$25 in API fees. Separately, all my Claude sessions that day together used close to a fifth of my subscription's weekly allowance. This experiment was only part of that, but it wasn't cheap either.

## Results

The model under test was Haiku 5.5, 1,512 calls in total, with a second check on Sonnet 5.5.

- Plain prompting caught 76.4% of the planted problems.
- The question bank, association library and assertion scrutiny caught 74.5%, 74.3% and 74.6%: all slightly lower, and all "not better" under the pre-set rule.
- On Sonnet, plain prompting again came out on top at 89.0%.
- Asking three times and merging reached 80.5%, 4.1 points above a single run. That was the only consistent gain, but it fell short of the 5-point bar, so it counts as "undetermined".
- "Fewer assertive words in the prompt" won on the first 12 documents but didn't replicate on the next 24. Combined it's undetermined, most likely chance.

## What this does and doesn't show

The claim is narrow: at this scale, with these two models, on a "find the planted problems" task, none of the three methods added 5 points or more. It says nothing about other tasks and doesn't rule out smaller effects. The test documents were AI-written, the same model family wrote both the questions and the question bank, and each method was tested in only one form.

The biggest weakness is scoring: automatic hit detection agreed with item-by-item judgments from another model only 77% of the time, below the 85% I required in advance, so every conclusion is provisional.

For me, its main use was giving me a reason to stop: right now there's no evidence that growing the question bank or association library is worth it. The specs, test documents, raw outputs and scoring code are all public, and a rerun costs about US$25. If you have a prompting trick you're sure works, swap it in and see.

Full data, code and limits: https://github.com/onholdlab/lab-notes/tree/main/llm-review-methods-2026-12
