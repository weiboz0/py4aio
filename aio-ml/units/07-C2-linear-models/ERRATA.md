# C2-linear-models Errata

## Practice p10 and p14: the supplied weights were not trained on the printed data

**Corrected:** 2027-01-01 (Plan aio-016)

Both problems call their tables weights of models that were trained on the seeded data.
Almost no row was: the numbers were invented.

Both tables are real fits now, rounded as the text says.
p14 has another seed, because on the old data the path does not have the dip that question (d) asks about.
Your code for the old tables was right if it evaluated them correctly; the expected numbers are new.
A test fits every such table again from the printed data.

## Practice p14: what the held-out rows are for

**Corrected:** 2027-01-01 (Plan aio-016)

The problem chose a strength on rows that it called the test set.
Rows that help to choose are validation rows; a final test needs other rows.
The text says so now, and the names in the code are unchanged.

## Practice p16: an impossible training total

**Corrected:** 2027-01-01 (Plan aio-016)

Two ridge models that were fitted to the same training data, with the printed weights and strengths, cannot have the two totals that the text printed before this correction.
Model B's total is 11.5 now.
No answer changed.

## Lesson 03, Section 6, Checkpoint 6 and Section 8: invented weights

**Corrected:** 2027-01-01 (Plan aio-016)

The tables of Section 6 were not fits of the lesson's data.
With the true fits some sentences changed too: under L2 not every weight shrinks at every step, and a strong L1 penalty also drops a feature that matters.
Section 8 called a guess the result of a training run.

## Lesson 01: two wrong errors, and a claim about the mean that went too far

**Corrected:** 2027-01-01 (Plan aio-016)

Checkpoint 4, answer 1: candidate D has the errors 4.864 and 1.872.
Section 3 said without limits that the mean makes scores comparable; it now says where that ends.
