# plumbline-corpus

Independent second reviews of what [Plumbline](https://github.com/use-plumbline/plumbline)
reports on real Soroban contracts.

**Status: ready for reviewers. No second reviews yet** ([report](docs/second-reviews.md)).

## Why

Plumbline publishes how often each rule is right, over 324 findings in 12 public
repositories. **One person made every one of those judgements.** Plumbline's own
documentation says so. A second person deciding the same findings without seeing the first
answer is how you learn whether the published figures hold.

## Review one finding

No setup, only Python 3.12 or newer. It takes a few minutes and is one pull request.

```sh
git clone https://github.com/use-plumbline/plumbline-corpus.git
cd plumbline-corpus
make next                      # or: make next RULE=missing-auth
```

That prints a finding, a link to the exact line at the pinned commit, and a template to
fill in. [How to decide](docs/reviewing.md) is one page. Then run `make report check`.

**Do not look at `data/first-review.tsv` first.** It holds the first answers. If you have
seen the answer, your review is still welcome: set `"blind": false`, and it is kept apart.

## What is here

| | |
|---|---|
| `data/findings.tsv` | Every finding, from Plumbline at the commit in `data/pins.json` |
| `data/first-review.tsv` | The first reviewer's verdicts, copied from Plumbline |
| `reviews/<finding>/<reviewer>.json` | One file per second review |
| `docs/second-reviews.md` | Agreement per rule, written by `make report` |

## What it is not

- Not a measure of what Plumbline misses. That is
  [plumbline-testbed](https://github.com/use-plumbline/plumbline-testbed).
- Not ground truth. Two people can agree and both be wrong.
- Not a copy of anyone's contracts. Findings link to the original repositories.

## Limits

- "Blind" is the reviewer's word. The first verdicts are public, and nothing here can
  check who has read them.
- Agreement is not reported as a statistic below 30 blind reviews.
- When Plumbline changes what it reports, the findings here have to be imported again.

## Licence

Apache-2.0
