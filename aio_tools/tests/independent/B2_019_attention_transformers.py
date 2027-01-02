"""Independent solutions of B2-019-attention-transformers, written from the statements and lessons alone."""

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
    "B2-019-p06": [("opus: only what the words say; a truth value is no number, and every dtype is checked first", '''\
import numpy as np


def scaled_dot_product_attention_np(q, k, v):
    for a in (q, k, v):
        if not np.issubdtype(a.dtype, np.number):
            raise TypeError("the dtype must be numeric")
    for a in (q, k, v):
        if np.issubdtype(a.dtype, np.complexfloating):
            raise ValueError("complex input")
        if a.ndim != 2:
            raise ValueError("each input must have rank 2")
        if 0 in a.shape:
            raise ValueError("empty axis")
        if not np.isfinite(a).all():
            raise ValueError("each input must be finite")
    if q.shape[1] != k.shape[1]:
        raise ValueError("q and k must share d_k")
    if k.shape[0] != v.shape[0]:
        raise ValueError("k and v must share n_k")
    q, k, v = (np.asarray(a, dtype=np.float64) for a in (q, k, v))
    scores = q @ k.T / np.sqrt(k.shape[1])
    powers = np.exp(scores - np.max(scores, axis=1, keepdims=True))
    weights = powers / np.sum(powers, axis=1, keepdims=True)
    return weights, weights @ v


q = np.array([[1, 0]])
k = np.array([[1, 0], [0, 1]])
v = np.array([[2, 0], [0, 4]])
weights, output = scaled_dot_product_attention_np(q, k, v)
assert weights.shape == (1, 2) and output.shape == (1, 2)
print(weights, output)
'''), ("opus: each input is checked whole before the next; a truth value counts as a number; lists are taken", '''\
import numpy as np


def checked(a):
    a = np.asarray(a)
    if a.ndim != 2 or a.shape[0] == 0 or a.shape[1] == 0:
        raise ValueError("a nonempty matrix is needed")
    if a.dtype.kind == "c":
        raise ValueError("complex input")
    if a.dtype.kind not in "biuf":
        raise TypeError("the dtype must be numeric")
    a = a.astype(np.float64)
    if not np.all(np.isfinite(a)):
        raise ValueError("nan or infinity")
    return a


def scaled_dot_product_attention_np(q, k, v):
    q, k, v = checked(q), checked(k), checked(v)
    n_q, d_k = q.shape
    n_k, d_v = v.shape
    if k.shape != (n_k, d_k):
        raise ValueError("the dimensions do not fit")
    # columns are queries here, so the softmax runs down each column
    turned = (k / np.sqrt(d_k)) @ q.T
    top = np.exp(turned - np.max(turned, axis=0))
    weights = (top / np.sum(top, axis=0)).T
    output = (v.T @ weights.T).T
    assert weights.shape == (n_q, n_k) and output.shape == (n_q, d_v)
    return weights, output


weights, output = scaled_dot_product_attention_np([[1, 0]], [[1, 0], [0, 1]], [[2, 0], [0, 4]])
print(weights, output)
''')],
    "B2-019-p07": [("opus: only what the words say, with every assert inside the function", '''\
import numpy as np


def batched_self_attention_np(x):
    assert x.dtype == np.float64
    assert x.ndim == 3
    B, N, D = x.shape
    scores = x @ x.swapaxes(-1, -2) / np.sqrt(D)
    numer = np.exp(scores - scores.max(axis=-1, keepdims=True))
    weights = numer / numer.sum(axis=-1, keepdims=True)
    output = weights @ x
    assert scores.shape == (B, N, N) and scores.dtype == np.float64
    assert weights.shape == (B, N, N) and weights.dtype == np.float64
    assert output.shape == (B, N, D) and output.dtype == np.float64
    return scores, weights, output


x = np.arange(12).reshape(2, 3, 2) / 10
scores, weights, output = batched_self_attention_np(x)
print(scores, weights, output)
'''), ("opus: x is scaled before the product, a helper does the softmax, and the asserts stand outside", '''\
import numpy as np


def softmax_last(s):
    top = np.max(s, axis=2)[:, :, None]
    e = np.exp(s - top)
    return e / np.sum(e, axis=2)[:, :, None]


def batched_self_attention_np(x):
    small = x / np.sqrt(np.sqrt(x.shape[2]))
    scores = small @ small.swapaxes(-1, -2)
    weights = softmax_last(scores)
    return scores, weights, weights @ x


x = np.arange(12).reshape(2, 3, 2) / 10
assert x.dtype == np.float64
scores, weights, output = batched_self_attention_np(x)
for result, shape in ((scores, (2, 3, 3)), (weights, (2, 3, 3)), (output, (2, 3, 2))):
    assert result.shape == shape and result.dtype == np.float64
''')],
    "B2-019-p08": [("opus", '''\
import numpy as np


def causal_attention_np(q, k, v):
    N, d_k = q.shape
    allowed = np.tril(np.ones((N, N), dtype=bool))
    mask = np.where(allowed, 0.0, -np.inf)
    scores = q @ k.T / np.sqrt(d_k) + mask
    numer = np.exp(scores - scores.max(axis=1, keepdims=True))
    weights = numer / numer.sum(axis=1, keepdims=True)
    return mask, weights, weights @ v


q = k = np.eye(3)
v = np.arange(6).reshape(3, 2)
mask, weights, output = causal_attention_np(q, k, v)
assert mask.shape == (3, 3) and weights.shape == (3, 3) and output.shape == (3, 2)
assert np.all(weights[np.triu_indices(3, 1)] == 0.0)
assert mask.dtype == weights.dtype == output.dtype == np.float64
print(mask, weights, output)
'''), ("opus: positions are compared, and each row is a softmax over the whole masked row", '''\
import numpy as np


def causal_attention_np(q, k, v):
    q = np.asarray(q, dtype=np.float64)
    k = np.asarray(k, dtype=np.float64)
    v = np.asarray(v, dtype=np.float64)
    N = len(q)
    place = np.arange(N)
    mask = np.zeros((N, N))
    mask[place[None, :] > place[:, None]] = -np.inf
    weights = np.empty((N, N))
    for i in range(N):
        row = k @ q[i] / np.sqrt(q.shape[1]) + mask[i]
        row = np.exp(row - np.max(row))
        weights[i] = row / np.sum(row)
    output = weights @ v
    return mask, weights, output


q = np.eye(3)
k = np.eye(3)
v = np.arange(6).reshape(3, 2)
mask, weights, output = causal_attention_np(q, k, v)
''')],
    "B2-019-p09": [("opus: only what the words say; an integer is an int of Python, so a NumPy integer is refused", '''\
import numpy as np


def sinusoidal_table(length, width):
    if not isinstance(length, int) or not isinstance(width, int):
        raise TypeError("length and width must be integers")
    if length <= 0 or width <= 0 or width % 2 != 0:
        raise ValueError("length and width must be positive, and width even")
    pos = np.arange(length, dtype=np.float64)[:, None]
    rate = np.exp(-np.log(10000.0) * np.arange(0, width, 2) / width)
    table = np.empty((length, width), dtype=np.float64)
    table[:, 0::2] = np.sin(pos * rate)
    table[:, 1::2] = np.cos(pos * rate)
    return table


X = np.eye(6, dtype=np.float64)[[0, 2, 1, 3]]
table = sinusoidal_table(4, 6)
positioned = X + table
assert table.shape == (4, 6) and positioned.shape == (4, 6)
assert table[0].tolist() == [0, 1, 0, 1, 0, 1]
print(table, positioned)
'''), ("opus: entry by entry; True is refused, a NumPy integer is taken, each argument is checked whole", '''\
import numpy as np


def positive(value):
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise TypeError("an integer is needed")
    if value < 1:
        raise ValueError("a positive integer is needed")
    return int(value)


def sinusoidal_table(length, width):
    length = positive(length)
    width = positive(width)
    if width % 2:
        raise ValueError("width must be even")
    table = np.empty((length, width))
    for pos in range(length):
        for i in range(width // 2):
            angle = pos / 10000 ** (2 * i / width)
            table[pos, 2 * i] = np.sin(angle)
            table[pos, 2 * i + 1] = np.cos(angle)
    return table


table = sinusoidal_table(4, 6)
X = np.eye(6, dtype=np.float64)[[0, 2, 1, 3]]
positioned = X + table
''')],
    "B2-019-p10": [("opus: only what the words say; the function asserts the float64 of the contract", '''\
import numpy as np


# split: heads[b, r, n, c] = x[b, n, r * (D // h) + c]
def split_heads(x, h):
    B, N, D = x.shape
    assert x.dtype == np.float64
    assert D % h == 0
    heads = x.reshape(B, N, h, D // h).transpose(0, 2, 1, 3)
    assert heads.shape == (B, h, N, D // h) and heads.dtype == np.float64
    return heads


# concat: x[b, n, d] = heads[b, d // d_h, n, d % d_h]
def concat_heads(heads):
    B, h, N, d_h = heads.shape
    x = heads.transpose(0, 2, 1, 3).reshape(B, N, h * d_h)
    assert x.shape == (B, N, h * d_h) and x.dtype == np.float64
    return x


x = np.arange(48, dtype=np.float64).reshape(2, 3, 8)
heads = split_heads(x, 2)
assert np.array_equal(concat_heads(heads), x)
print(heads)
'''), ("opus: the feature axis is brought to the front, cut there, and put back; any dtype is kept", '''\
import numpy as np


def split_heads(x, h):
    B, N, D = x.shape
    features_first = x.transpose(2, 0, 1)
    return features_first.reshape(h, D // h, B, N).transpose(2, 0, 3, 1)


def concat_heads(heads):
    B, h, N, width = heads.shape
    features_first = heads.transpose(1, 3, 0, 2).reshape(h * width, B, N)
    return features_first.transpose(1, 2, 0)


x = np.arange(48, dtype=np.float64).reshape(2, 3, 8)
heads = split_heads(x, 2)
back = concat_heads(heads)
assert heads.shape == (2, 2, 3, 4) and heads.dtype == np.float64
assert back.shape == x.shape and back.dtype == x.dtype and (back == x).all()
''')],
    "B2-019-p23": [("opus: the given stack, its axes swapped, then a reshape", '''\
concatenated = heads.transpose(1, 0, 2).reshape(N, D)
d_h = D // h
index_map = {(n, d): (d // d_h, n, d % d_h) for n in range(N) for d in range(D)}
for (n, d), (head, same_n, c) in index_map.items():
    assert concatenated[n, d] == heads[head, same_n, c]
    print((n, d), "->", (head, same_n, c))
print(concatenated)
score_memory = B * h * N * N
fits = score_memory <= BUDGET
score_memory_4 = 1 * 4 * 3 * 3
print(score_memory, fits, score_memory_4, score_memory_4 <= BUDGET)
# D only sets the head width D // h. Each head compares N tokens with N tokens, so it holds N * N scores.
'''), ("opus: H0 and H1 side by side", '''\
concatenated = np.hstack([H0, H1])
index_map = []
for n in range(3):
    for d in range(4):
        head, head_coordinate = divmod(d, 2)
        index_map.append(((n, d), (head, n, head_coordinate)))
        assert concatenated[n, d] == (H0, H1)[head][n, head_coordinate]
print(index_map, concatenated)


def score_count(B, h, N):
    return B * h * N * N


print(score_count(1, 2, 3), score_count(1, 2, 3) <= BUDGET, score_count(1, 4, 3))
'''), ("opus: an empty table, filled through the index map", '''\
concatenated = np.empty((N, D))
for n in range(N):
    for d in range(D):
        concatenated[n, d] = heads[d // (D // h), n, d % (D // h)]
        print((n, d), (d // (D // h), n, d % (D // h)), concatenated[n, d])
print(B * h * N * N, B * h * N * N <= BUDGET, 1 * 4 * 3 * 3)
''')],
}
