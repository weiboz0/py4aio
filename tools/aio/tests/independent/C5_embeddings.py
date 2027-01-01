"""Independent solutions of C5-embeddings, written from the statements and lessons alone."""

SOLUTIONS = {
    "C5-p21": [("opus", '''\
def nearest_indices(similarities, query_index, k):
    scores = np.array(similarities, dtype=float)
    scores[query_index] = -np.inf
    order = np.argsort(-scores, kind="stable")
    return order[:k]

neighbors = nearest_indices(similarities, 3, 4)
self_excluded = bool(np.all(neighbors != 3))
tied = np.flatnonzero(similarities == 0.913)
tie_order_ok = bool(np.array_equal(neighbors[np.isin(neighbors, tied)], tied))
print(neighbors, self_excluded, tie_order_ok)
'''), ("opus: the query is taken out of the finished ranking", '''\
def nearest_indices(similarities, query_index, k):
    negated = -similarities.copy()
    order = np.argsort(negated, kind="stable")
    candidates = order[order != query_index]
    return candidates[:k]

neighbors = nearest_indices(similarities, query_index=3, k=4)
self_excluded = 3 not in neighbors
tie_order_ok = neighbors[:3].tolist() == [1, 2, 5]
print(neighbors, self_excluded, tie_order_ok)
''')],
    "c5-try-nearest-neighbor-search": [("opus", '''\
def places(table, names, first, second):
    i, j = names.index(first), names.index(second)

    def place(row, query, other):
        order = np.argsort(row)[::-1]
        ranked = order[order != query]
        return int(np.flatnonzero(ranked == other)[0]) + 1

    return place(table[i], i, j), place(table[j], j, i)

print(places(shop_table, shop_words, "kettle", "teapot"))
'''), ("opus: one more than the number of nearer words, without a sort", '''\
def places(table, names, first, second):
    i, j = names.index(first), names.index(second)
    others = np.arange(len(names))
    p = 1 + np.sum(table[i][others != i] > table[i, j])
    q = 1 + np.sum(table[j][others != j] > table[j, i])
    return (p, q)

print(places(shop_table, shop_words, "kettle", "teapot"))
''')],
}
