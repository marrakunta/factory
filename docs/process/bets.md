# Bets: from an idea card to a demo a buyer can click

The idea projects ("Идеи": demand pull, "tech": capability push) keep their cards and gates in the private
`ventures` repo. Projects cannot see each other's memory, so the repo is the only channel. A **bet** is the
factory's short answer to one card: a clickable demo on real inputs that the idea project can take to buyers.
It is not a product: no spec, lanes or gates.

## Rules
1. **Request.** The idea project writes `bets/<slug>.md` in `ventures` for a card that passed its G1 and deal
   math: buyer, the one claim the demo must prove, 10 realistic inputs, the kill/continue threshold, a deadline.
2. **Pick.** The owner picks a bet on a yes/no card in the factory chat. One bet at a time, next to at most two
   active products in `projects.yaml`. The card names the Railway service the bet will create and its running
   cost: the owner's yes covers that one service and nothing else. The first pick card also names the private
   `bets` repo; after that yes the picking thread creates it and adds it to the project's repositories.
3. **Build.** One Opus thread, 2-3 days, a week at most. Web demos start from `/design-system:new-product` and pass
   `/design-system:review` before the owner sees them (ADR 0012). Code lives in the private `bets` repo, one
   folder per bet; one throwaway Railway service per live bet. `make verify` there is lint plus a smoke test.
4. **Show.** The owner gets the stand link and the numbers (accuracy on the 10 inputs, cost per unit, gain over
   the manual way), each labelled проверено or гипотеза.
5. **Answer.** The build thread appends the result to `bets/<slug>.md` (link, numbers, what was checked). The
   idea project turns it into evidence on the card and runs the buyer conversations.
   The demo link goes to a buyer only after a separate owner yes asked by the idea project: a page a buyer can
   open counts as publishing.
6. **Decide.** By the request's threshold: kill (the card keeps the reason, the service is removed after the
   owner's yes), go on by hand for a first client, or become a product. A bet becomes a product only after a paid
   pilot (the card's G5): then `docs/process/new-product.md`, a row in `projects.yaml` and the normal spec flow.
   Demo code is rewritten through a spec, not promoted.

## Limits
- Outreach, publishing a page, paid APIs and any spend stay with the idea project's approval rules: only after
  the owner's yes. A bet thread never contacts anyone.
- No real customer data in a demo; no secrets in the repo.
- This extends lab mode (`docs/process/threads.md`): a bet may deploy, but only to its own throwaway stand,
  never into a product repo.
- The morning standup (`skills/standup.md`) lists the live bet and its deadline next to the tails.
