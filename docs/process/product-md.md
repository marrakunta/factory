# PRODUCT.md rules

Every product repo has `PRODUCT.md`: one page, "how the product works now", for the owner. Plain Russian, no code, no file names. It describes only what is merged to main. No roadmap: at most one short "Чего пока нет" section, a few lines, no task or spec ids. It is the only product document the owner reads besides `REPORT.md`.
- Created by `bootstrap_product.sh` from `templates/PRODUCT.md`.
- Updated in the last lane of every spec (the task list's final lane owns it, and its lane issue says so), before G4. The G4 digest links it.
- Specs approved before this rule: the orchestrator adds the `PRODUCT.md` duty to the last open lane issue of the spec.
- Kept to one page: when it grows, the weekly weeding trims it.
