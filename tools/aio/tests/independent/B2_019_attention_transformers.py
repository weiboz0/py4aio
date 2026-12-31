"""Independent solutions of B2-019-attention-transformers's Try-its, written from the page's text alone."""

SOLUTIONS = {
    "b2019-try-matrix-transpose": [("opus", '''\
hour_match = signals.swapaxes(-1, -2) @ signals
''')],
    "b2019-try-scaled-dot-product": [("opus", '''\
gaps = np.sqrt(key_width) * np.log(row_weights.max() / row_weights)
''')],
    "b2019-try-attention-mask": [("opus", '''\
real = np.arange(pair_scores.shape[2])[None, None, :] < key_lengths[:, None, None]
masked_scores = np.where(real, pair_scores, -np.inf)
'''), ("a very low score is allowed", '''\
masked_scores = pair_scores.copy()
for b, n in enumerate(key_lengths):
    masked_scores[b, :, n:] = -1e9
''')],
    "b2019-try-causal-self-attention": [("opus", '''\
leaks = [(i, j) for i in range(len(seen_weights)) for j in range(i+1, len(seen_weights)) if seen_weights[i, j] != 0]
''')],
    "b2019-try-multi-head": [("opus", '''\
def one_head(batch, heads, r):
    d = batch.shape[-1]
    if d % heads != 0:
        raise ValueError('heads')
    w = d // heads
    return batch[:, :, r*w:(r+1)*w]
picked = one_head(projected, 3, 1)
''')],
    "b2019-try-sinusoidal": [("opus", '''\
last_angles = (table_length-1) / 10000 ** (np.arange(0, table_width, 2) / table_width)
n_slow = int((last_angles < 1).sum())
''')],
}
