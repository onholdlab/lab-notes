Web version: https://onholdlab.com/lab-notes/same-prompt-same-picture-2026-12/en/

# We asked an AI for the same iced drink 14 times. All 14 had mint.

ONHOLDLAB, 2026-12-26, [繁體中文](README.zh-Hant.md)

![Fourteen iced drinks made by the same AI from the same text](site/img/wall-drink.webp)

All 14 pictures came from the same text, given to the same AI (Claude Opus 5.6) 14 times: a freshly poured iced drink, in an illustration style, that makes you want it right now. The text didn't say what should go in the glass. Each run started fresh, so the AI never saw its earlier pictures.

All 14 have mint, a slice of fruit on the rim, ice on the table and cut fruit beside the glass. Thirteen have a red-and-white straw. Thirteen have a teal wall.

One at a time, they look good. Side by side, they are nearly the same picture.

[Open the interactive page](site/) to play every animation, or tap an item such as "straw" or "street lamp" to see which pictures have it.

## Why we did this

These pictures were made to answer a different question: if you first work out what people should feel, and then what to draw, is the result better than just asking for the picture? Claude designed and ran the experiment. I brought the question and that method.

When I looked at the results, I thought they looked really good. Then Claude put the pictures for each prompt side by side, and we saw how alike they were. So we went back and counted.

## How it worked

- Claude Opus 5.6 wrote code that draws a six-second looping animation. There were six prompts. Each was run directly 9 to 17 times with exactly the same text. The number varies because one group's run count was set by cost.
- One AI looked at the direct results and listed eight items per prompt. The first six were things it saw often that the text hadn't asked for. The last two were there for comparison.
- Two other AIs counted separately. The pictures were shuffled and mixed with pictures from other methods, and the counters weren't told which was which. They agreed on 877 of 896 calls (98%).

## Results

| Prompt and runs | In every picture | Also common |
| --- | --- | --- |
| Iced drink, 14 runs | Mint, fruit on the rim, ice on the table, cut fruit | Red-and-white straw 13, teal wall 13 |
| Rainy window, 17 runs | Two cups, a street lamp | Steam from a cup 14–16, curtains 14–15, cone of light under the lamp 11–13 |
| Teleport, 13 runs | Big moon or sun, two platforms, starts on the left, cape or scarf, stars | Brick platforms 12 |
| Candle, 14 runs | Hanging lamp, curtains, city outside | Mug 13, matchbox 13, cat 11 |
| Wet hair, 9 runs | Seen from behind, blurred lights, reflections on the ground | Blown to the right 8, long and loose 8–9, blotchy jacket 7–9 |
| Breakfast table, 9 runs | Big planet outside, a hand reaching in, toast | Blueberries 8, fried egg 7, floating yellow drink 7 |

A range means the two counters disagreed. Teleport was actually run 14 times, but one result was completely black and isn't counted.

The last two items on each list, included for comparison, were less common: about 45% on average.

To our eyes, the breakfast tables look the least alike: the table, the colors and what the hands are doing all change. The drinks look the most alike. That is our impression, not a ranking based on the counts.

![Seventeen rainy windows made by the same AI from the same text](site/img/wall-rain.webp)

## Does a different method make them less alike?

The same experiment had two other methods, run three times per prompt:

| Method | How often those six items appeared, on average |
|---|---|
| Ask directly | 93–94% |
| First look up what the real thing looks like, then draw | 75–80% |
| First decide what people should feel, work out what to draw, then draw | 38% |

The last one is much lower. Four things to keep in mind:

- With the last two methods, the AI could also search the web, then look at screenshots of its work and fix it once. They cost about three times as much. For the direct method we counted the first version. So the drop can't all be credited to starting from a feeling.
- The six items were picked from the direct results, so the direct number was always going to be high.
- There are only three pictures per prompt.
- A new method can bring new habits. All three breakfast tables made with the last method have a person upside down, and that person always wears a teal top.

Having fewer of these items doesn't make a picture better, either. We also had an AI judge, without knowing the method, which picture better conveyed the feeling in the prompt. The last method beat asking directly on all 6 prompts, but it cost about three times as much. So the fair comparison is with other ways to spend the same money: asking directly many times and picking one, or revising one picture several times. We decided beforehand that it had to win at least 5 of 6 prompts. It won only 4 against each, so it didn't pass. On eight new prompts, compared with revising several times, it won only 2.

## What this does and doesn't show

- This is one model, six prompts and one way of writing them. Other models or prompts may not repeat themselves this much.
- We had no people draw the same prompts. People often put straws in iced drinks too, so we don't know how alike 14 human drawings would be.
- The items were picked after seeing the pictures, not predicted. The numbers describe how alike this batch is.
- Every prompt also contained the line "Make visuals look better." It doesn't say what to add, but it may be part of why extra objects appear.
- Our text said not to show faces. That may be why the wet-hair pictures are all seen from behind, so that one isn't purely the AI's habit.
- The text also said what people should feel, such as "waiting for someone". Two cups may be how the AI reads that. What we saw is that it picks the same reading every time.
- The AIs that picked the items, counted them and judged the pictures were all Claude. No person counted or judged. The counters saw only seconds 1, 3 and 5 of each animation, so you may notice other moments when you play them.

## What others have found

We weren't the first to notice this.

- [Artificial Hivemind](https://arxiv.org/abs/2510.22954) (2025) tested language models on a large set of open-ended questions. It found that one model keeps giving similar answers, and that different models resemble each other too.
- [A later paper](https://arxiv.org/abs/2609.33936) (2026) argues that this evidence isn't strong enough: answers to the same question will always be somewhat similar, so the comparison has to be stricter. We have a similar gap, because we have no human drawings to compare with.
- [Image models](https://arxiv.org/abs/2601.00090) have been tested as well. Repeating one prompt gave little variety.

We haven't compared our results with theirs directly. What we did differently was have the AI write code for animations instead of generating images, and publish every direct run so you can look for yourself.

## What you can try

If you make pictures with AI, run the same prompt five times and put the results side by side. List whatever shows up every time, then decide whether to keep it.

That is our suggestion after looking at this batch. We haven't tested whether it leads to better pictures.

## What is and isn't public

- `site/`: the interactive page, plus code and screenshots for 113 animations.
- `files/counts.json`: the full text given to the AI for each prompt, the eight items, and both counters' calls on every picture. In Chinese, as used.
- `files/spec.py`: the full text used for each method. In Chinese, as used. The PLAN and AMENDMENTS files it mentions are internal and not included.

The individual votes from the blind judging, and the results from the remaining methods, aren't included. The whole experiment, including those parts, cost about US$82 in API fees, calculated from usage.
