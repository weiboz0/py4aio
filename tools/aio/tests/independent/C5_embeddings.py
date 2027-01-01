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
}
