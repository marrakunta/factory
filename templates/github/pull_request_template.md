## Intent
<!-- One sentence: what this PR is for. Link the lane issue: Closes #N -->

## Done contract
<!-- Written before the code, 3-8 lines: done when ...; checked by (commands, scenarios, screens at 360/768/1440 px, both themes). The reviewer judges the diff against this. -->

## Spec coverage
<!-- Spec NNN: decisions §x.y and acceptance scenarios A_ this PR implements, and how each is proven (test name, e2e, screenshot). -->

## Risk and door
- Risk: low | medium | high  <!-- high: data model, migrations, deletions, auth, secrets, money, external contracts -->
- Door: two-way | one-way  <!-- one-way = expensive to undo -->

## Behaviour before / after
| Behaviour | Before | After |
|---|---|---|

## Primitives touched
<!-- Reused, extended, new or removed, and why. Update docs/primitives.yaml in this PR. -->

```mermaid
flowchart LR
```

## Cleanup
<!-- None | Done in this PR: ... | Later: open an issue saying when it can be deleted -->

## Verification
- [ ] Every behaviour change is already in a merged spec (spec first, then code)
- [ ] `make verify` green
- [ ] Each acceptance scenario above has a test or a recorded demo
- [ ] Clicked through every user-visible change; screenshots at 360, 768 and 1440 px in both themes (or short video) attached

## Decisions made without asking
<!-- Ambiguities you resolved yourself, and why they do not change a spec behaviour. -->
