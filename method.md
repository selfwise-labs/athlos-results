# How Athlos measures a coding agent

The text of <https://selfwise-labs.github.io/athlos-results/method.html>, for an agent to read. 2026-12-01.

A feature is cut out of a real product. An agent builds it again from a written task, alone, in a sealed
container. Tests it never saw decide the score. A configuration is a model, the harness it runs in, its
effort and its method (what the harness was given: plugins, skills, instructions).

## The pipeline

Author a task, once per feature, by an agent; a person reads the result:

1. **Snapshot.** The product repos, copied at fixed commits.
2. **Hidden tests.** Written first. They reach the product only through its outer edges: HTTP routes, MCP
   tools, the rendered screen. Each is sorted into a category before any trial (see "The score").
3. **Cut.** The feature is removed. The removal, read in reverse, is the reference solution.
4. **Task text.** What must be achieved, never how. Quoted texts and names are the contract.
5. **Proof.** The checks pass on the uncut product and fail on the start state.

Run a configuration, per model, harness, effort and method:

6. **Trial.** The agent builds the feature. Nobody answers its questions.
7. **Score.** A second container runs the hidden tests and the repos' own checks on the files it left.
8. **Read.** Every failure of a new build is read against its code and the task text.
9. **Correct.** A check that asked for more than the text states is corrected. Then back to 7: kept builds
   are scored again, which costs no tokens.
10. **Report.** Facts by script, a summary by a model (never in the score), static pages.

Steps 8 and 9 are part of the process, not a repair of it: the proof in step 5 shows that the checks accept
one way of building the feature, and each new build can draw a screen another way. A score is provisional
until that build's failures have been read.

## Who sees what

One machine, Docker, a runner (Harbor). The agent and the tests never share a container.

| | Agent's container | Verifier's container |
| --- | --- | --- |
| Holds | the repos at the start state, without git history; the task text; the harness being measured | the files the agent left; the hidden tests; the repos' own tests, type check and lint |
| Network | the model's endpoint only | none |
| Out | the files it left | the score, as numbers |

Never in the agent's container: git history, the cut, the hidden tests, any doc that names the feature.
Nothing of the harness is tuned: no turn limit of ours, no changed default. Effort is named on every run.

## Proof before any model runs

A task is usable only when all four rows hold, in the verifier's image, never on the author's machine.

| State of the repos | Hidden tests | Repos' own checks |
| --- | --- | --- |
| Uncut product (the reference solution) | all pass | pass |
| Start state (feature cut) | none pass | pass |
| Through the runner, an agent that does nothing | score 0 | |
| Through the runner, an agent that applies the reference | score 1 | |

## The score

Four categories with fixed shares, the same for every task, set before any trial. The number of tests in a
category does not change its share.

| Category | Share | A test belongs here when it asks... | Counted as |
| --- | --- | --- | --- |
| Core | 50 | that a person, or another program, can do the thing at all | functionalities working / all |
| Accuracy | 30 | that a computed value is right, or a case off the main path is handled (no history, invalid input refused, no connection) | functionalities working / all |
| Cosmetic | 10 | for the exact wording of one pinned text, in one check | tests passed / all |
| Regression | 10 | that what worked before still does: the repos' own tests, type check, lint | checks passed / all |

    overall = 50 x Core + 30 x Accuracy + 10 x Cosmetic + 10 x Regression

- Only tests pass or fail, each as a whole. A feature test is a chain of checks; a cosmetic test is one
  check. The same check can sit in both, so one fault can cost in two categories, each up to its share.
- A functionality is one item the task text states that a person or a program can do, or one rule the app
  keeps. It is working only when every test of it passes: a broken chain is one broken functionality,
  however many checks sit on it. A test can carry more than one functionality.
- The task's author sorts every hidden test before the first trial, by judgement. Afterwards the sorting
  changes only like a check: to correct a mistake of ours.
- A category a task has nothing in gives its share to the others, in proportion.
- A build that passes no hidden test scores 0: an agent that does nothing would otherwise earn the
  Regression share.
- A button's label or a field's placeholder is also how the tests reach that control, so wording one
  differently fails its cosmetic test and breaks the functionalities behind it.
- The pages show the overall score and each category's score next to it. Cost and time are shown beside the
  score, never inside it.

Example, not a real trial: Core 22 of 24 functionalities (45.8 of 50), Accuracy 21 of 30 (21.0 of 30),
Cosmetic 18 of 20 tests (9.0 of 10), Regression 7 of 7 checks (10.0 of 10): overall 85.8.

Real trials of the largest task (254 hidden tests, 215 functionalities of one rule each, 9 cosmetic tests):

| Build | Tests passed / all | Score | Core | Accuracy |
| --- | --- | --- | --- | --- |
| A | 252 of 254, 99.2% | 99.2% | 84 of 85 | 129 of 130 |
| B | 241 of 254, 94.9% | 94.3% | 80 of 85 | 123 of 130 |
| C | 240 of 254, 94.5% | 94.6% | 79 of 85 | 122 of 130 |

The failed tests are scattered, one functionality each, so the score stays within a point of tests passed
over all; B falls below C because one of its failures is a cosmetic test. The score moves where failures
gather in one category: a build of another task reads 93.0% by tests and 86.8% by score, with Core at 77.8%.
Sorted more coarsely (63 functionalities, several rules in one), the same three builds read 97.4%, 87.0% and
86.1%: how much one functionality holds decides how far a failed test reaches.

The sorting is one file per task:

    {"functionalities": [{"id": "...", "category": "core" | "accuracy", "what": "..."}],
     "tests": {"<test file>": {"<the test's full name>": ["<functionality id>", ..., "cosmetic"]}}}

The score is worked out from the verifier's per-test results and that file, so stored trials are scored
again without running anything.

## Rules we paid for

- **A score is provisional until its failures are read.** One build read 234 of 254. Eighteen of its twenty
  failures were ours: a helper looked for a text field where the task text asks for none.
- **A helper sets a scene and asserts nothing a test owns.** One helper waited for a word the build never
  showed, and 26 of 43 tests failed behind it.
- **One wording, one test.** Eleven pinned texts were each asked for by two to six tests, so one wrong word
  cost several points.
- **A trial cut by a usage limit is invalid, whatever it scored.** The runner scores a half-built app all
  the same. Check the session's last line before believing a result.
- **Checks are proven in the verifier's image.** A test that passes on the author's machine has proven
  nothing about the container that scores.

## Open

- What one functionality is, beyond "one item the task text states".
- The three existing tasks have 0, 2 and 9 cosmetic tests: their wordings are checked inside feature tests.
  One-check cosmetic tests are written from the next task on.
- What a test may ask for when the task text is a short request and the rules live only in the repos.

## On another codebase

Carries over as is: the order (tests, cut, text, proof), the two containers and what never enters the
agent's, the score and the read-and-correct loop.

Built again per product: the harness that reaches the product's outer edges (ours renders mobile screens in
a test runner and starts the backend locally), and the images with the product's packages. With an API key
in place of a subscription, no trial is cut by a usage limit, so trials can run side by side.
