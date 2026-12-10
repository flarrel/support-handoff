"""Compare the local classifier and keyword routing on fixed example requests."""
import json

from workflow import EXAMPLES, Router, keyword_route, normalize, prepare


def evaluate(choose, cases, runbooks):
    correct = 0
    clarify = 0
    invalid_sources = 0
    errors = []
    for index, (expected, locale, resource, details) in enumerate(cases, 1):
        fields = normalize({"locale": locale, "resource": resource, "details": details})
        draft = prepare(fields, choose, runbooks)
        actual = draft["route"]
        if actual == expected:
            correct += 1
        else:
            errors.append({"case": index, "expected": expected, "actual": actual})
        if expected is None and draft["questions"] and not draft["source"]:
            clarify += 1
        if actual is not None:
            source = draft["source"]
            if source["title"] != runbooks[actual]["title"] or source["excerpt"] != runbooks[actual]["text"]:
                invalid_sources += 1
    return {"correct": correct, "needs_details": clarify, "invalid_sources": invalid_sources, "errors": errors}


def main():
    cases = json.loads((EXAMPLES / "holdout.json").read_text(encoding="utf-8"))
    runbooks = json.loads((EXAMPLES / "runbooks.json").read_text(encoding="utf-8"))
    local = evaluate(Router().choose, cases, runbooks)
    print(json.dumps({
        "total": len(cases),
        "ambiguous": sum(case[0] is None for case in cases),
        "keyword": evaluate(keyword_route, cases, runbooks),
        "local": local,
    }, indent=2))
    return int(local["correct"] < 24 or local["needs_details"] != 6 or local["invalid_sources"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
