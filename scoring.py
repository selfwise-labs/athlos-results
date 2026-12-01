"""The score of one trial, by category. One file, standard library only.

    python scoring.py check <scoring.json> [<test report>]
    python scoring.py score <scoring.json> <test report> [<own checks>]

Four categories with fixed shares, the same for every task:

    Core 50        a person, or another program, can do the thing at all
    Accuracy 30    a computed value is right, or a case off the main path is handled
    Cosmetic 10    the exact wording of a text that is only shown, one check per test
    Regression 10  the repos' own checks still pass (tests, type check, lint)

Core and Accuracy count functionalities. A functionality is one rule: one thing a person or a program can
do, or one rule the product keeps. It is working only when every test tagged with it passes. Cosmetic
counts tests, Regression counts checks. A test may carry more than one tag. A category a task has nothing
in gives its share to the others, in proportion. A build that passes no hidden test scores 0.

<scoring.json> is written by the task's author before the first trial:

    {"functionalities": [{"id": "...", "category": "core" | "accuracy", "what": "..."}],
     "tests": {"<test file>": {"<the test's full name>": ["<functionality id>", ..., "cosmetic"]}}}

<test report> is the hidden tests' result, in one of two forms:

    [{"file": "<test file>", "name": "<the test's full name>", "ok": true}, ...]
    the output of `jest --json` (testResults[].assertionResults[], a file named by its last path part)

<own checks> is {"<check name>": true | false, ...}, or a file that holds that object under "own".
"""
import json
import pathlib
import sys

SHARES = {"core": 50, "accuracy": 30, "cosmetic": 10, "regression": 10}
UNITS = {"core": "functionalities", "accuracy": "functionalities", "cosmetic": "tests", "regression": "checks"}


def problems(sorting, names=None):
    """What is wrong with a sorting. names: the (file, full name) of every hidden test, when known."""
    out, funcs, used, seen = [], {}, set(), set()
    for f in sorting.get("functionalities", []):
        if set(f) != {"id", "category", "what"}:
            out.append(f"a functionality has the keys id, category and what: {f}")
            continue
        if f["category"] not in ("core", "accuracy"):
            out.append(f"{f['id']}: the category is core or accuracy")
        if f["id"] in funcs or f["id"] == "cosmetic":
            out.append(f"{f['id']}: the id is used twice or is reserved")
        funcs[f["id"]] = f
    for file, tests in sorting.get("tests", {}).items():
        for name, tags in tests.items():
            seen.add((file, name))
            if not tags or len(set(tags)) != len(tags):
                out.append(f"no tag, or one twice: {file} | {name}")
            for tag in tags:
                if tag != "cosmetic" and tag not in funcs:
                    out.append(f"unknown tag {tag!r}: {file} | {name}")
                used.add(tag)
    out += [f"functionality without a test: {fid}" for fid in funcs if fid not in used]
    if names is not None:
        out += [f"hidden test not sorted: {file} | {name}" for file, name in sorted(set(names) - seen)]
        out += [f"sorted, but not a hidden test: {file} | {name}" for file, name in sorted(seen - set(names))]
    return out


def score(sorting, tests, own):
    """tests: [{"file", "name", "ok"}]. own: {check: passed}, or None when no such check ran.

    Returns {"overall": 0..1, "<category>": {"passed", "total", "score"} or None, "broken": [functionality ids]}.
    A sorted test with no result (its file did not load) counts as failed."""
    ok = {(t["file"], t["name"]): t["ok"] for t in tests}
    working = {f["id"]: True for f in sorting["functionalities"]}
    cosmetic = []
    for file, names in sorting["tests"].items():
        for name, tags in names.items():
            passed = ok.get((file, name), False)
            for tag in tags:
                if tag == "cosmetic":
                    cosmetic.append(passed)
                elif not passed:
                    working[tag] = False
    counts = {c: [working[f["id"]] for f in sorting["functionalities"] if f["category"] == c] for c in ("core", "accuracy")}
    counts["cosmetic"] = cosmetic
    counts["regression"] = list((own or {}).values())
    out, weight, total = {}, 0, 0.0
    for c, share in SHARES.items():
        if not counts[c]:
            out[c] = None
            continue
        s = sum(counts[c]) / len(counts[c])
        out[c] = {"passed": sum(counts[c]), "total": len(counts[c]), "score": s}
        weight += share
        total += share * s
    # Without this an agent that does nothing would get the Regression share for having broken nothing.
    out["overall"] = total / weight if weight and any(ok.values()) else 0.0
    out["broken"] = [fid for fid, w in working.items() if not w]
    return out


def read(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def tests_of(report):
    """Either form of a test report as [{"file", "name", "ok"}]."""
    if isinstance(report, list):
        return report
    out = []
    for suite in report["testResults"]:
        file = pathlib.PurePosixPath(suite["name"].replace("\\", "/")).name
        if not suite["assertionResults"]:
            out.append({"file": file, "name": "(the file did not run)", "ok": False})
        out += [{"file": file, "name": a["fullName"], "ok": a["status"] == "passed"} for a in suite["assertionResults"]]
    return out


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("check", "score") or (sys.argv[1] == "score" and len(sys.argv) < 4):
        sys.exit(__doc__)
    sorting = read(sys.argv[2])
    tests = tests_of(read(sys.argv[3])) if len(sys.argv) > 3 else None
    if sys.argv[1] == "check":
        names = None if tests is None else [(t["file"], t["name"]) for t in tests if t["name"] != "(the file did not run)"]
        found = problems(sorting, names)
        for p in found:
            print("PROBLEM", p)
        by = {c: sum(1 for f in sorting["functionalities"] if f["category"] == c) for c in ("core", "accuracy")}
        n = sum(len(v) for v in sorting["tests"].values())
        cosmetic = sum("cosmetic" in tags for v in sorting["tests"].values() for tags in v.values())
        print(f"{n} tests sorted, {by['core']} core and {by['accuracy']} accuracy functionalities, {cosmetic} cosmetic tests"
              + ("" if names is not None else " (not compared with a test report)"))
        sys.exit(1 if found else 0)
    own = read(sys.argv[4]) if len(sys.argv) > 4 else None
    if own is not None and isinstance(own.get("own"), dict):
        own = own["own"]
    result = score(sorting, tests, own)
    for c, share in SHARES.items():
        part = result[c]
        print(f"{c:<11}{share:>3}  " + ("nothing in this category" if part is None
                                        else f"{part['passed']} of {part['total']} {UNITS[c]}, {100 * part['score']:.1f}%"))
    print(f"overall         {100 * result['overall']:.1f}%")
    for fid in result["broken"]:
        print("broken", fid)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
