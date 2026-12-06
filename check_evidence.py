"""Read a local architecture case and show which decision checks have evidence."""

import argparse
from datetime import date
import json
from pathlib import Path
import sys


STATES = {"unknown", "declared", "observed", "enforced", "monitored"}


def parse_date(value):
    return date.fromisoformat(value)


def positive_count(value, field):
    if type(value) is not int or value < 1:
        raise ValueError(f"{field} must be a positive integer")
    return value


def index_rows(rows, kind):
    if not isinstance(rows, list):
        raise ValueError(f"{kind} must be a list")
    index = {}
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in index:
            raise ValueError(f"invalid or repeated {kind} ID {key!r}")
        index[key] = row
    return index


def scope(row, dependencies):
    dependency_id = row["dependency"]
    route = row["route"]
    if dependency_id not in dependencies:
        raise ValueError(f"unknown dependency {dependency_id!r}")
    if route not in dependencies[dependency_id]["routes"]:
        raise ValueError(f"unknown route {route!r} for {dependency_id}")
    return dependency_id, route


def evidence_index(rows, dependencies):
    index = index_rows(rows, "evidence")
    for row in index.values():
        scope(row, dependencies)
        if row["state"] not in STATES:
            raise ValueError(f"invalid evidence state for {row['id']}")
        if not row["pointer"].strip():
            raise ValueError(f"missing evidence pointer for {row['id']}")
        parse_date(row["recorded_on"])
        if "sample" in row:
            sample = row["sample"]
            total = positive_count(sample["total"], "sample total")
            passed = sample["passed"]
            if type(passed) is not int or not 0 <= passed <= total:
                raise ValueError(f"invalid sample pass count for {row['id']}")
    return index


def review_check(check, index, dependencies, as_of):
    intended_scope = scope(check, dependencies)
    expected_state = check["expected_state"]
    if expected_state not in STATES - {"unknown"}:
        raise ValueError(f"invalid expected evidence state for {check['label']}")
    expected_result = check["expected_result"]
    max_age = positive_count(check["max_age_days"], "max_age_days")
    min_sample = check.get("minimum_sample")
    if min_sample is not None:
        positive_count(min_sample, "minimum_sample")

    linked_id = check["evidence_id"]
    record = index.get(linked_id)
    if record is None:
        return f"linked evidence {linked_id!r} is missing" if linked_id else "no evidence linked"
    if scope(record, dependencies) != intended_scope:
        return f"{linked_id} belongs to {record['dependency']} / {record['route']}"
    if record["state"] != expected_state:
        return f"{linked_id} is {record['state']}. This check needs {expected_state} evidence"
    age = (as_of - parse_date(record["recorded_on"])).days
    if not 0 <= age <= max_age:
        return f"{linked_id} has date {record['recorded_on']} outside the {max_age}-day review window"
    if record["result"] != expected_result:
        return f"{linked_id} records {record['result']!r}. Expected {expected_result!r}"
    if "expected_profile" in check and record.get("profile") != check["expected_profile"]:
        return f"{linked_id} records profile {record.get('profile')!r}. Expected {check['expected_profile']!r}"
    if min_sample is not None:
        sample = record.get("sample")
        if not sample or sample["total"] < min_sample or sample["passed"] != sample["total"]:
            return f"{linked_id} needs at least {min_sample} trials with every trial passing"
    return None


def show_case(case, as_of):
    dependencies = index_rows(case["dependencies"], "dependency")
    if not dependencies:
        raise ValueError("the case must contain at least one dependency")
    index = evidence_index(case["evidence"], dependencies)
    decision = case["decision"]
    review_on = parse_date(decision["review_on"])
    print(f"{case['service']} | {decision['id']} | as of {as_of.isoformat()}")
    print(case["scenario"])
    print(f"Recorded decision - {decision['position']}")
    review_state = "review due" if as_of >= review_on else "next review"
    print(f"Owner - {decision['owner']} | {review_state} {review_on.isoformat()}")
    print("\nDependency inventory")
    for dependency in dependencies.values():
        print(f"  {dependency['id']} | {dependency['label']} | {dependency['purpose']} | {dependency['owner']}")
        horizon = dependency.get("information_and_horizon")
        if horizon:
            print(f"    {horizon}")
        for route in dependency["routes"]:
            states = sorted({r["state"] for r in index.values() if
                             r["dependency"] == dependency["id"] and r["route"] == route})
            print(f"    {route}: {', '.join(states) if states else 'unknown'}")

    for group in (decision["pilot"], decision["production"]):
        print(f"\n{group['label']}")
        checks = group["checks"]
        if not checks:
            raise ValueError(f"missing decision checks for {group['label']}")
        open_count = 0
        for check in checks:
            reason = review_check(check, index, dependencies, as_of)
            if reason:
                status = f"OPEN - {reason}"
                open_count += 1
            else:
                record = index[check["evidence_id"]]
                status = f"MATCH - {record['id']}"
                if record.get("profile"):
                    status += f" | {record['profile']}"
                if "sample" in record:
                    sample = record["sample"]
                    status += f" | {sample['passed']}/{sample['total']} trials"
            print(f"  {check['label']}: {status}")
        print(f"  {len(checks) - open_count} of {len(checks)} checks matched")

    print("\nRecorded exceptions")
    exceptions = index_rows(case["exceptions"], "exception")
    if not exceptions:
        print("  None recorded.")
    for row in exceptions.values():
        scope(row, dependencies)
        expiry = parse_date(row["expires_on"])
        state = "EXPIRED" if as_of >= expiry else "OPEN"
        print(f"  {row['id']} | {state} | {row['dependency']} / {row['route']} | {row['owner']}")
        print(f"    Expiry {expiry.isoformat()} | allowed scope: {row['allowed_scope']}")
        print(f"    Closure evidence: {row['closure_evidence']}")
    print("\nA match describes a record. Release authority stays with the named decision owner.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, help="local JSON case file")
    parser.add_argument("--as-of", type=parse_date, help="review date in YYYY-MM-DD format")
    args = parser.parse_args()
    try:
        with args.case.open(encoding="utf-8") as source:
            case = json.load(source)
        show_case(case, args.as_of or parse_date(case["as_of"]))
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as error:
        parser.exit(2, f"Cannot review case: {error}\n")


if __name__ == "__main__":
    main()
