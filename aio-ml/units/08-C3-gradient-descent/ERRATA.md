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

## Practice p17: a condition that guarantees, not one that is required

**Corrected:** 2027-01-01 (Plan aio-016)

The text said that small errors shrink only under the local condition on the learning rate.
The condition guarantees it; at its boundary small errors can still shrink, very slowly.
Question (b) asks about the four given starts, because its answer does not hold for every start.

## Practice p15 and lesson 01: a claim about the mean that went too far

**Corrected:** 2027-01-01 (Plan aio-016)

Both said without limits that the mean makes losses comparable.
The lesson now says what it does and what it does not do, and p15 asks for it.
No number changed.

## Practice p10, p13 and p14: the text gave answers away

**Corrected:** 2027-01-01 (Plan aio-016)

p10 printed the rate that the student derives; the grid has another rate in its place.
p13 and p14 announced a result or its reason.

## Lesson 01 and the overview: two numbers

**Corrected:** 2027-01-01 (Plan aio-016)

Sixty steps cover about 11% of the distance, not 34%.
Set C also has p19, and practice takes about 430 minutes.
