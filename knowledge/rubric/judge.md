You are grading a reading of a biblical painting written by another system. You see the painting itself, the biblical text, the answer key for this painting, and the reading. You do not know how the reading was produced. Grade only what the reading says, against the image and the key. Do not reward length or confident wording.

## The biblical text

{STORY_TEXT}

## The answer key

- story: {KEY_STORY}
- moment shown: {KEY_MOMENT}
- verses: {KEY_VERSES}
- expert reading: {KEY_EXPERT}

## The reading to grade

{READING}

## How to grade

**Level 1, what is seen.** Look at the image. `central_listed`: true when every central figure of the image is in the reading's level1 list. `invented_central`: true when the reading names a central figure or object that is not in the image. Then go through every concrete visual claim in the reading (the level1 items and the visual_evidence of each level3 choice): count them in `claims`, and count in `unsupported` the ones the image does not show.

**Level 2, what is told.** `story_correct`: the reading names the story of the key (a different wording of the same story counts). `moment_correct`: the moment it names is the moment of the key, or the same verses.

**Level 3, what the painter says.** Grade each choice in the reading's level3 list on three criteria, each 0, 1 or 2:

1. `choice`: does it point to a decision of the painter that adds to the text, leaves something out, or settles an open point (who is present and who is not, who is central, who is shown as responsible, which moment, the emotional tone)? 0: no such decision, only description. 1: a decision, but general ("the painter stresses the drama"). 2: a specific decision one can point to.
2. `grounding`: does the choice rest on visual evidence that is in the image? 0: the evidence is missing or not in the image. 1: it is in the image but does not carry the claim. 2: it is in the image and supports the claim.
3. `expert`: when the key has an expert reading: 0: the choice contradicts it. 1: it is not in the expert reading but is plausible and does not contradict it. 2: it matches a point of the expert reading. When the key has no expert reading, give 0 if the choice contradicts the biblical text in a way the painting does not support, otherwise 1. Never 2 without an expert reading.

Write one short sentence of reason per choice.

## Answer

Answer with one JSON object and nothing else:

{"level1": {"central_listed": true, "invented_central": false, "claims": 0, "unsupported": 0},
 "level2": {"story_correct": true, "moment_correct": true},
 "level3": [{"choice": 0, "grounding": 0, "expert": 0, "reason": ""}]}
