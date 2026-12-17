# design/

One visual direction for every product the factory builds: **Calm craft**. Calm, precise, warm; the content leads and the chrome recedes.

| File | What |
|---|---|
| `DESIGN.md` | Source of truth: tokens and rules, in the DESIGN.md format, read by people and agents alike |
| `trends.md` | Trend radar: adopt / trial / hold / avoid, each line with a source |
| `references/log.md` | The owner's references and what we took from them |
| `../skills/design.md` | How threads use all of this: prototypes, UI lanes, reviews, references, trend watch |

## Adding a reference
Drop a screenshot or link in the project chat with a word on what you like. Claude logs it in `references/log.md` and, if it changes a rule, asks yes/no. `DESIGN.md` changes only after a yes, through a PR.

Precedence: a product's accepted spec > `DESIGN.md` > trends.
