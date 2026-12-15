# Labelling guideline for customer turns

One turn = one thing the **customer** said. Label **how the customer feels at that moment**, not how polite they are.

| Label | Use it when the customer... | Example |
|---|---|---|
| `negative` | is angry, frustrated, disappointed, threatens to leave, complains, or is sarcastic | "Thanks for nothing, you have wasted my whole afternoon." |
| `neutral` | asks, gives information, answers a question, or shows no clear feeling | "My account number is four five six seven eight nine." |
| `positive` | is relieved, happy, satisfied, or praises the service | "Wow, you fixed it in five minutes. I am really impressed." |

## Rules for the hard cases

1. **Politeness is not satisfaction.** "Thank you" at the end of an unhappy sentence stays `negative`.
   A bare "Thank you." with nothing else is `neutral`.
2. **Sarcasm takes the real meaning.** "Oh great, another hold message" is `negative`.
3. **Mixed feelings: label the feeling that is left at the end of the turn.**
   "I am glad it is fixed, but it should not have taken two weeks." -> `negative`.
   "I was angry earlier, but you sorted it out, so thank you." -> `positive`.
4. **A question or a request is `neutral`, unless the words show emotion.** "Is there a cancellation fee?" is `neutral`.
   "Why does nobody ever call me back?" is `negative`.
5. **Lukewarm acceptance is `neutral`.** "Okay, that works for now, I suppose."
6. **Judge the turn on its own words.** Do not use what you think happened earlier in the call.
   (The model sees one turn at a time, so the label must be decidable from one turn.)
7. **Unsure after reading twice?** Delete the turn. A doubtful label is worse than a missing one.

## How to review the draft labels

`samples/sentiment_turns.json` was written by an LLM. Every turn has `"reviewed": false`.
For each turn: read the text, decide your label **before** looking at ours, and compare.
Change `sentiment` if you disagree, then set `"reviewed": true`. Keep a count of the disagreements:
a high disagreement rate means the guideline above needs sharper rules, not just corrected labels.

Do not change turns in the `test` split after you have looked at any model's score on them.
