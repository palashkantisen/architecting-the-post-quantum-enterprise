# Harbour Books migration exercise

This exercise accompanies Appendix A of *Architecting the Post-Quantum Enterprise*. It uses the [Harbour Books case](harbour_books.json), the [evidence checker](check_evidence.py) and a [blank worksheet](worksheet.json) for a service of your own.

On GitHub, select **Code**, then **Download ZIP**, and extract the folder. Run the exercise from the extracted folder with Python 3.9 or newer. The script reads a local JSON case and prints a review. The Harbour Books case, dates and evidence are fictional. Use safe labels and pointers to evidence stored under the controls your organisation already uses.

```text
python3 check_evidence.py harbour_books.json
```

On Windows, use `py -3 check_evidence.py harbour_books.json` if Python is available through the `py` launcher.

Five pilot checks match their records, including two sets of 18 viewer negotiations and a separate set of 12 relay negotiations. The isolated rollback rehearsal and all six production checks stay open. The report shows why each row is open. The recorded decision keeps the approved production policy while the service owner collects origin and recovery evidence.

Each match uses the linked evidence record, the same dependency and route, the required evidence state and the expected result. Checks can also require an exact profile and a minimum number of passing trials. Prohibited behaviour that an approved control rejected is recorded as `enforced`. A supplier statement remains `declared` until a test records its own observation. A match helps the service owner review a decision. Approval stays with the named owner and the applicable change process.

## Try the exercise

1. Make a copy of `harbour_books.json`. Find the production check called `Primary 1 origin support`. Change its `evidence_id` to `P1-VIEWERS-1`. Run the copy. Look at the dependency and route in the resulting `OPEN` line. They identify the test listener that supplied the evidence.
2. Restore that original link. In `P1-VIEWERS-1`, change `sample.passed` from 18 to 17 and run again. The first viewer check opens. The second viewer and relay samples still match.
3. Change the review date without editing the case by running `python3 check_evidence.py harbour_books.json --as-of 2027-04-01`. The review becomes due and the February pilot evidence falls outside the checks' 30-day window.
4. Use `worksheet.json` to record one service of your own. Add a row for each purpose and boundary you care about. Put different endpoints or regions into distinct routes. Give production recovery its own evidence even when the primary environment has already passed a test.

## Use the book alongside the case

| Case field | Where to begin in the book |
| --- | --- |
| `dependencies` | Chapter 9 and Appendix A1. Give each cryptographic operation a purpose, an owner and a scope. |
| `evidence` | Chapters 9 and 19 and Appendix A1. Use the evidence state that describes the source, and record the date and pointer. |
| `decision` | Chapter 8 and Appendix A2. Record what the owner allows now and which evidence the next review needs. |
| `pilot` and `production` under `decision` | Chapters 17 and 19 and Appendix A4. Follow each part of the route. Give the relay, the managed origin and recovery their own tests. |
| `exceptions` | Appendix A4. Keep the allowed scope, owner, expiry and closure evidence on the same record. |

## Record another check

Add an entry to `evidence` with `id`, `dependency`, `route`, `state`, `result`, `pointer` and `recorded_on`. Use dates in `YYYY-MM-DD` format. Keep `dependency` and `route` identical to the inventory entry. Copy the evidence ID into the corresponding check. Use `null` for a check awaiting evidence.

Use `expected_result` to state what a successful test must show. The exercise compares this text with the recorded `result`, so give each test a short, repeatable result label. If the check has `expected_profile`, use the exact same label in `profile`. A check with `minimum_sample` needs at least that many trials and a `sample` record where `passed` equals `total`. Keep comparable results for fresh connections, resumption and retries in distinct records when they matter.

An exception record takes `id`, `dependency`, `route`, `owner`, `expires_on`, `allowed_scope` and `closure_evidence`. The review marks an exception expired on its expiry date. Enter the decision's review date separately. The script returns exit code 0 for a readable report, even when checks are open, and exit code 2 for an invalid or unreadable case.
