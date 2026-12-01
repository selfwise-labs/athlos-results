# How Athlos measures a coding agent

The text of <https://selfwise-labs.github.io/athlos-results/method.html>, for an agent to read. 2026-12-01.

Files next to this one, to take along ("Who does each step" says what each is for):

- <https://selfwise-labs.github.io/athlos-results/task-author.md>: the recipe of the agent that authors a task
- <https://selfwise-labs.github.io/athlos-results/scoring.py>: the score, one file, standard library only
- <https://selfwise-labs.github.io/athlos-results/summary-prompt.md>: the prompt of the trial summary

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
- A functionality is one rule: one thing the task text states that a person or a program can do, or one
  rule the product keeps. Most have 1 test, some 2 to 4 that ask for the same rule with other values. It is
  working only when every test of it passes: a broken chain is one broken functionality, however many checks
  sit on it. A test can carry more than one functionality. Different rules are never put into one
  functionality: a failed rule would break the others with it.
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
again without running anything. `scoring.py` is that calculation:

    python scoring.py check <scoring.json> [<test report>]     is every hidden test sorted, each once?
    python scoring.py score <scoring.json> <test report> [<own checks>]

The test report is a list `[{"file", "name", "ok"}]` or the output of `jest --json`. The own checks are
`{"<check name>": true | false}`. On the 79 stored trials it gives the score the pages show.

## Who does each step

One agent recipe, one model prompt and scripts. There are no skills. Every trial so far ran with method
none: the measured harness as installed, with no plugin, skill or instruction file of ours.

| Step | Done by | To take |
| --- | --- | --- |
| 1 Snapshot | a script: `git archive` of each repo at a fixed commit into one folder | built per product |
| 2 to 5 Author | one agent per task, on the largest model, with the recipe. For a large feature: one author per part of the feature, one after the other, then one for the cut and the joined text | `task-author.md` |
| after 5 | a person reads the cut, the text and the tests | |
| 6 Trial | the runner starts the harness being measured in the agent's container | "Running a trial" below |
| 7 Score | the task's `tests/test.sh` in the verifier's container writes per-test results and each existing check by name; a script works the score out | `scoring.py` |
| 8, 9 Read and correct | the session that runs the benchmark, with the person. No agent file: the steps are "Reading a build's failures" below | |
| 10 Report | a script for the facts and the pages; one call to a small model with no tools for the summary | `summary-prompt.md` |

`task-author.md` is the recipe three tasks were authored under, with the product's names and the project's
own commands taken out: its table "What the project provides" is filled in once per benchmark. In that
form it has not been run. What the recipe took in practice: about 45 minutes and 270,000 tokens for one
part of a feature with 40 hidden tests and one round of review.

What a recipe did not prevent, so check it in the author's report:

- An author told to read every test may work from the tests' titles and say so only in its report.
- Each author of a part checks its own texts. Nobody owns what all parts share (the routes the tests open)
  unless the dispatch names an owner.
- A cut of the scope made while authoring is named to the person at once, with what it saves.

## What a task records before any run

**Type**: simple, medium or complex. It measures how much the repos already tell the agent, not the size of
the cut. Four counts read off the cut; the highest column decides.

| | simple | medium | complex |
| --- | --- | --- | --- |
| Outer edges whose format the repos hold no example of | 0 | 1 | 2 or more |
| A feature of the same shape already in the repos | yes, complete | partial: each layer has a precedent, not together | none |
| Rules a code read cannot reveal and the text must state | 1 | 2 | 2 or more, one over time, concurrency or consent |
| Existing tests whose meaning shifts, or stored data that must migrate | 0 | 0 or 1 | 1 or more, or a migration |
| Time limit for the agent | 45 minutes | 2 hours | 4 hours |

A rule that lives only in the code and that a test asks for makes a task unfair, not complex.

**Statement**: explicit (every rule a hidden test asks for is in the task text) or implicit (a short ask,
the rest is in the repos). All tasks so far are explicit. With an explicit statement the text is the answer
sheet whatever its length: such a task measures volume and care, and small current models reach about 94%
of the largest one.

## Running a trial

What held on our machine (Harbor 0.27, Docker Desktop, Claude Code and OpenCode as harnesses):

- The harness is in the agent's image at a pinned version. A sealed container cannot download it at start.
- The only host the agent's container reaches is the model's endpoint, named to the runner. Check it once
  from inside the container: other hosts must not answer.
- The credential goes in through the environment only. Search a trial's files for it afterwards.
- Effort is passed on every run and stored with the trial. A harness's default differs per model and its
  log does not record it. A harness may also send no effort at all, and then the provider's default applies,
  which differs per model too: check what the harness sends before the first trial.
- No limit of ours except the task's time: no turn limit. A default of the harness stays, and what it costs
  a configuration is that configuration's result. One setting is ours, because its default exists only in a
  run without a person: a headless Claude Code run stops background subagents 10 minutes after the main
  agent's last turn and drops their work, so every trial sets `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`.
- What comes back is the folder the agent worked in, without installed packages and build output.
- The verifier installs a package the build vendored from the build's own files, not from its image.
- A task text above about 32,000 characters cannot go on a command line on Windows: hand it over as a file.
- One attempt per configuration by default. On one task three attempts of a strong configuration read 41,
  43 and 43 of 43 tests, of a weaker one 41, 42 and 37, of a weak one 13, 0 and 40: a gap between two
  configurations that is smaller than that is not a ranking.

Before a trial's score is believed:

- The runner left no exception. It scores a half-built folder all the same.
- The session's last result line is not the usage limit's sentence. Check that line only: a search of the
  whole log took a valid trial for a cut one.
- No background subagent ended as stopped.
- An agent that asked a question and waited has failed by itself: the text says nobody answers.

## Reading a build's failures

Steps 8 and 9, for every first build of a configuration on a task:

1. Keep the verifier's output as it ran next to the trial.
2. Group the failed tests by where each stopped (the first frame of the failure). Many tests stopping at
   one line of a helper point at the helper, not at the build.
3. For each failure read three things: the test, the build's code, the task text. The build is at fault
   when the text states what the test asks and the build does not do it. The check is at fault when it asks
   for more than the text states, or reaches the thing by a way the text does not demand.
4. Two builds failing the same test is a reason to read the test again, and still not proof against it.
5. Correct the check, never the task text. Break the rule in a copy of the reference solution and see the
   corrected test fail.
6. Run the correction on the reference solution, the start state and every kept build before believing it:
   only the touched tests between rounds, everything once at the end. A correction made for one build is
   owed to the others in the same shape.
7. The limit: a button's label or a field's placeholder that the text pins stays the only way the tests
   reach that control. Any other way to find it is a second assumption about the build.
8. The pages show the corrected score and not the correction: it is the checks being repaired, not the
   model's result.
9. Write each remaining failure's cause into the task's notes.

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

## Settled and open

Settled and built, 2026-12-01: the shares; only tests pass or fail; Core and Accuracy count
functionalities; one functionality is one rule; each category's score is reported next to the overall; cost
and time beside the score, never inside it.

Open:

- The three existing tasks have 0, 2 and 9 cosmetic tests: their wordings are checked inside feature tests.
  One-check cosmetic tests are written from the next task on.
- What a test may ask for when the task text is a short request and the rules live only in the repos.

## On another codebase

Carries over as is: the order (tests, cut, text, proof), the two containers and what never enters the
agent's, the score with `scoring.py`, the author's recipe, the summary prompt and the read-and-correct loop.

Built again per product: the harness that reaches the product's outer edges (ours renders mobile screens in
a test runner and starts the backend locally), the images with the product's packages, the snapshot and cut
commands, and the script that writes the pages. With an API key in place of a subscription, no trial is cut
by a usage limit, so trials can run side by side.
