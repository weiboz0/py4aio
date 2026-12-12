"""The learning-website content export (design 012 part A; plan 101).

`py4kids-tools export` turns each `site: true` book into a versioned, schema-checked JSON bundle.
The bundle schema lives in `schema/bundle.schema.json`; its `$id` ends in SCHEMA_VERSION.
"""

# 3.1.0: the `stdin-cases` check kind and the `lines` whitespace mode (plan acsl-cases-001;
# first written as 2.2.0 -> 2.3.0 on its branch, rebased onto tryit-001's 3.0.0);
# 3.0.0: the `try-it` item kind, an item's `block` and the `tryit-panel` block (plan tryit-001 B;
# breaking: the closed `kind` enum gains a value);
# 2.2.0: an item's given and cases (plan cases-001 B);
# 2.1.0: entry.concepts, a lesson block's teaches (plan site-ux-001 C);
# 2.0.0: aio books (plan aio-003 C); 1.1.0: check.cpu_ms, answer_figures (plan 104 C).
SCHEMA_VERSION = "3.1.0"
