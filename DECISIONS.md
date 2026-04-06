# DECISIONS.md

## Decision log

### 2026-04-06 — Multi-bot workflow for Meural Canvas
Decision:
Use Meural Canvas as the first project to test a split workflow between Brian, Proteus, and Pan.

Why:
- real project with existing context
- good candidate for small, testable slices
- allows planning, implementation, and human validation to be separated cleanly

### 2026-04-06 — Role split
Decision:
- Brian owns direction, approvals, and functional/E2E testing
- Proteus owns planning, architecture, review, and slice definition
- Pan owns implementation of one approved slice at a time

Why:
- keeps product judgment with the human
- avoids planning drift
- constrains the coding agent to manageable tasks

### 2026-04-06 — Task sizing strategy
Decision:
Keep Pan's work units intentionally small, explicit, and immediately testable.

Why:
- Pan is running on a smaller local model
- smaller slices reduce drift and improve reliability
- easier to review and validate incrementally
