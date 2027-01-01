"""Independent solutions of C10-cnn-transfer, written from the statements and lessons alone."""

SOLUTIONS = {
    "C10-p06": [("opus", '''\
def conv1d_valid(x, k):
    x = np.asarray(x, dtype=np.float64)
    k = np.asarray(k, dtype=np.float64)
    n_out = len(x) - len(k) + 1
    y = np.zeros(n_out)
    for i in range(n_out):
        y[i] = np.sum(x[i:i + len(k)] * k)
    return y


xa = np.array([3., 1., 4., 1., 5., 9., 2., 6.])
ka = np.array([1., -1., 2.])
y_a = conv1d_valid(xa, ka)
first_val = float(y_a[0])

rng = np.random.default_rng(SEED)
xc = rng.standard_normal(50)
kc = np.ones(7)
n_out_formula = 50 - 7 + 1
n_out_measured = int(conv1d_valid(xc, kc).shape[0])

k_step = np.array([-1., 1.])
sig = np.array([2., 2., 2., 5., 5., 1., 1.])
resp = conv1d_valid(sig, k_step)
jump_idx = int(np.argmax(np.abs(resp)))
'''), ("opus: a growing list of dot products, and the jump found by sorting", '''\
def conv1d_valid(x, k):
    width = k.size
    out = []
    start = 0
    while start + width <= x.size:
        out.append(x[start:start + width].astype(np.float64) @ k.astype(np.float64))
        start += 1
    return np.array(out, dtype=np.float64)


xa = np.array([3., 1., 4., 1., 5., 9., 2., 6.])
ka = np.array([1., -1., 2.])
y_a = conv1d_valid(xa, ka)
first_val = float(y_a[0])

rng = np.random.default_rng(SEED)
xc = rng.standard_normal(50)
kc = np.ones(7)
n_out_formula = 50 - (7 - 1)
n_out_measured = int(conv1d_valid(xc, kc).shape[0])

k_step = np.array([-1., 1.])
sig = np.array([2., 2., 2., 5., 5., 1., 1.])
resp = conv1d_valid(sig, k_step)
jump_idx = int(np.argsort(resp ** 2)[-1])
''')],
    "C10-p18": [("opus", '''\
def act_frac(stack):
    return float(np.mean(stack > 0))


def rough(stack):
    dx = np.abs(np.diff(stack, axis=2)).mean()
    dy = np.abs(np.diff(stack, axis=1)).mean()
    scale = np.abs(stack - stack.mean(axis=(1, 2), keepdims=True)).mean()
    return float((dx + dy) / (2 * scale))


af_A = act_frac(stack_A)
af_B = act_frac(stack_B)
rough_A = rough(stack_A)
rough_B = rough(stack_B)

label_A = "late"
label_B = "early"

deeper_shape = (1, 2048, 7, 7)
'''), ("opus: neighbors by slices, and labels read off the roughness", '''\
def act_frac(stack):
    return float(np.count_nonzero(stack > 0) / stack.size)


def rough(stack):
    across = np.abs(stack[..., 1:] - stack[..., :-1])
    down = np.abs(stack[..., 1:, :] - stack[..., :-1, :])
    flat = stack.reshape(stack.shape[0], -1)
    spread = np.abs(flat - flat.mean(axis=1)[:, None]).mean()
    return float(0.5 * (across.mean() + down.mean()) / spread)


af_A, af_B = act_frac(stack_A), act_frac(stack_B)
rough_A, rough_B = rough(stack_A), rough(stack_B)

label_A = "late" if rough_A < rough_B else "early"
label_B = "late" if rough_B < rough_A else "early"

shallow, deep = (1, 256, 56, 56), (1, 2048, 7, 7)
deeper_shape = deep if deep[1] > shallow[1] else shallow
''')],
    "C10-p22": [("opus", '''\
order = ["edges", "textures", "parts", "objects"]
rf_dir = "grows"
grid_dir = "shrinks"
channels_dir = "grows"
af_early = float((m_early > 0).mean())
af_late = float((m_late > 0).mean())
sparser = "late"
deep_shape = (1, 2048, 7, 7)
'''), ("opus: counts over sizes, and the sparser regime read off them", '''\
order = ["edges", "textures", "parts", "objects"]
rf_dir = "grows"
grid_dir = "shrinks"
channels_dir = "grows"
af_early = float(np.count_nonzero(m_early > 0) / m_early.size)
af_late = np.sum(np.where(m_late > 0, 1, 0)).item() / m_late.size
sparser = "late" if af_late < af_early else "early"
deep_shape = (1, 2048, 7, 7)
''')],
    "c10-try-convolution": [("opus", '''\
def find_kernel(signal, seen, bank):
    width = bank.shape[1]
    worst = []
    for kernel in bank:
        made = np.array([(signal[i:i + width] * kernel).sum() for i in range(len(seen))])
        worst.append(np.abs(made - seen).max())
    return int(np.argmin(worst))

print(find_kernel(device_readings, device_output, kernel_bank))
'''), ("opus: all windows times all kernels at once", '''\
def find_kernel(signal, seen, bank):
    starts = np.arange(len(seen))[:, None]
    windows = signal[starts + np.arange(bank.shape[1])]
    misses = np.abs(windows @ bank.T - seen[:, None]) > 0.05
    return np.argmin(misses.sum(axis=0))

print(find_kernel(device_readings, device_output, kernel_bank))
'''), ("opus: np.convolve flips, so it gets the mirrored kernel", '''\
def find_kernel(signal, seen, bank):
    for number, kernel in enumerate(bank):
        made = np.convolve(signal, kernel[::-1], mode="valid")
        if np.allclose(made, seen, atol=1e-6):
            return number

print(find_kernel(device_readings, device_output, kernel_bank))
''')],
}
