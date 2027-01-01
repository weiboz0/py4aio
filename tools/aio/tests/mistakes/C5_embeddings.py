"""Mistakes that students make in C5; read by `cases-check`, never run."""

MISTAKES = {
    "C5-p21": [
        ("the sort is the default one, which mixes tied words", 'np.argsort(-scores, kind="stable")',
         "np.argsort(-scores)"),
        ("a rising order is turned round, so tied words come last first", 'np.argsort(-scores, kind="stable")',
         'np.argsort(scores, kind="stable")[::-1]'),
        ("the smallest scores come first", 'np.argsort(-scores, kind="stable")', 'np.argsort(scores, kind="stable")'),
        ("the first of the ranking is dropped, whoever it is", "order[order != query_index]", "order[1:]"),
        ("the query is deleted before the sort, so later words move up one place",
         'order = np.argsort(-scores, kind="stable")\n    without_self = order[order != query_index]',
         'without_self = np.argsort(-np.delete(scores, query_index), kind="stable")'),
        ("the query is removed after the cut, so one word is missing",
         "without_self = order[order != query_index]\n    return without_self[:k]",
         "nearest = order[:k]\n    return nearest[nearest != query_index]"),
        ("the query stays in the list", "order[order != query_index]", "order"),
        ("the printed query and the printed number of words are used", "order[order != query_index]\n    return without_self[:k]",
         "order[order != 3]\n    return without_self[:4]"),
        ("words with the query's score are dropped with it", "order[order != query_index]",
         "order[scores[order] != scores[query_index]]"),
    ],
}
