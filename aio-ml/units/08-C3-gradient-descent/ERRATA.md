# C3-gradient-descent Errata

## Practice p18: which loss `at100` holds

**Corrected:** 2026-12-31 (Plan aio-011)

The statement asked for the loss "after step 100".
It counts steps from 0 elsewhere, so this could mean the step $t = 99$ or the step $t = 100$.

It now says "after the first 100 steps, that is, after the step $t = 99$".
No answer changed: the solution had this meaning from the start.

## Practice p19: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The verification cell derived each diagnosis from its trace, so it showed which field points to which bug.
The statement asked students not to read it first.

The statement now has a format check only: the transcripts are intact, and each diagnosis is used once.
Its text, its ban line and the title of the check changed to match.
The mapping from trace to bug is now in the solution's last cell, which compares it with the five diagnoses.
No answer changed.
