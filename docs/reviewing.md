# Deciding a finding

Open the link. Read the line, then as much around it as you need. Ask one question: **is
what the finding says about this code correct?**

| Verdict | When |
|---|---|
| `tp` | Yes. The code does what the finding says. |
| `fp` | No. Something the rule could not see makes it wrong: a check in a helper, a type, a value that can never be missing. |
| `undecidable` | The claim is accurate, but whether it is a defect depends on something the code does not show, such as who is meant to call it. |

Two things that trip people up:

- **It does not have to matter to be `tp`.** A teaching example with no authorization is
  still a function with no authorization. You are judging the claim, not the contract.
- **`undecidable` is not "I am not sure".** If more reading would settle it, keep reading.
  Say what information is missing.

`plumbline -explain <rule>` prints what each rule means to report.

## The fields

- `code`: copy the part of the line you judged. It shows you looked at the right place.
- `reasoning`: what makes the claim right or wrong. Name the line that decided it. "Looks
  correct" gives nobody anything to argue with.
- `blind`: `true` only if you had not seen the first verdict for this finding.

Decide it yourself. An AI tool may help you read the code, but the verdict has your name
on it, and you should be able to defend it.

## When you disagree

Good: that is what this is for. The report lists every disagreement. A maintainer takes
it to Plumbline, where either the published verdict or the rule changes. Reviews are not
edited afterwards to match.
