# COLLABORATION.md

This repo uses a three-party workflow:

- **Brian**: product owner, approver, human functional tester
- **Proteus**: planner, architect, reviewer, task slicer
- **Pan**: coder, debugger, implementer

The goal is to keep planning explicit, implementation constrained, and human approval built into the loop.

## Roles

### Brian
Owns:
- overall product direction
- roadmap approval
- approval of near-term piecemeal work
- functional and end-to-end scenario testing
- decisions involving taste, usefulness, risk, or release readiness

Should generally not be used for:
- unit testing
- repetitive mechanical verification
- low-level implementation details unless he wants to be involved

### Proteus
Owns:
- architecture and planning
- breaking work into small implementation slices
- writing and maintaining repo coordination docs
- reviewing Pan's work against acceptance criteria
- identifying tradeoffs, risks, and missing constraints
- proposing the next 2-4 slices, not a giant speculative master plan

Proteus should not plan in a vacuum. Major direction and each active slice should be approved by Brian.

### Pan
Owns:
- implementing the current approved slice
- small local debugging loops
- running mechanical checks relevant to the touched code
- reporting clearly in STATUS.md

Pan should not:
- redefine scope
- refactor unrelated systems
- make product decisions without approval
- combine multiple slices into one sprawling task

## Human-in-the-loop gates

### Gate 1: Direction approval
Before a new phase starts:
- Proteus proposes direction, objectives, and likely slices
- Brian approves, edits, or reprioritizes

### Gate 2: Slice approval
Before implementation:
- Proteus writes exactly one active implementation slice in HANDOFF.md
- Brian approves that slice before Pan starts

### Gate 3: Human functional test
After Pan completes a meaningful slice:
- Brian performs functional or end-to-end testing where appropriate
- findings are recorded in STATUS.md or fed back to Proteus for interpretation

### Gate 4: Deployment/change approval
Before deployment, service refreshes with risk, or external-facing changes:
- Brian explicitly approves

## Task sizing rules for Pan

Pan is currently running on a smaller local model. That means tasks must be intentionally small.

Each task should ideally:
- have one clear objective
- touch only a few files
- avoid unrelated refactors
- be completable in one focused implementation pass
- have explicit acceptance criteria
- be testable immediately

### Good task examples
- add a config file for slideshow timing
- implement a single watchdog check
- add logging around one service refresh path
- fix one reproducible bug in artwork rotation
- create one helper script with narrow responsibilities

### Bad task examples
- redesign the whole pipeline
- refactor the entire codebase
- make the system production-ready
- improve reliability everywhere
- add all missing features for the next release

## Required task template

Each active task in HANDOFF.md should include:

1. **Objective**
2. **Scope / files allowed to change**
3. **Constraints / non-goals**
4. **Acceptance criteria**
5. **How Pan should test it**
6. **What Pan must report back**

## Testing split

### Pan handles
- syntax/runtime sanity
- local script execution
- focused checks for touched code
- narrow regression checks in the area changed

### Brian handles
- functional testing
- end-to-end scenario testing
- visual/UX judgment
- "does this actually solve the problem?"
- "does this behave correctly in the real operating environment?"

### Proteus handles
- deciding what should be tested for a slice
- evaluating whether Pan's reported checks are sufficient
- translating Brian's functional feedback into the next engineering step

## Source of truth files

- **PLAN.md**: near-term roadmap and current phase
- **HANDOFF.md**: exactly one active approved task for Pan
- **STATUS.md**: latest implementation and test report
- **DECISIONS.md**: important architecture and product decisions
- **TESTING.md**: human test scenarios and expected results

Chat is not the source of truth. The repo is.

## Default workflow

1. Brian states goals for the next phase.
2. Proteus proposes direction and the next 2-4 slices in PLAN.md.
3. Brian approves or edits the plan.
4. Proteus writes one active slice in HANDOFF.md.
5. Pan implements the slice and updates STATUS.md.
6. Brian does functional/E2E testing where relevant.
7. Proteus reviews results and prepares the next slice.

## Escalation guidance

Use a stronger/slower local model for Pan only when needed, such as:
- tricky refactors
- subtle bug hunts
- tasks spanning several files with cross-cutting implications
- cases where Pan repeatedly fails the same narrow slice

Default to the faster model plus smaller task slices.
