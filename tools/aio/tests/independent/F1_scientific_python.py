"""Independent solutions of unit F1-scientific-python (plan aio-006, Phase F).

Written from the statements alone, before the reference solutions, the cases and the mistakes were
opened. Each entry is the editor text of one item: everything from the statement's first slot on.
"""

SOLUTIONS = {
    "F1-p01": [("opus", '''
hours = np.arange(0, 24, 1)
markers = np.linspace(0, 23, num=5)
blank = np.zeros_like(temps)

tuesday = temps[1, :]

noon = temps.T[12]

weekend_mornings = temps[-2:, 6:12]
print(weekend_mornings.shape)

warm_mask = ~(temps < 18)
warm_values = temps[warm_mask]
warm_count = len(warm_values)

mwf = temps[::2][:3]
picked = temps[[0, 3], [8, 20]]
''')],
    "F1-p02": [("opus", '''
fahrenheit = 32 + 1.8 * celsius

markup_col = markup.reshape(4, 1)
price_grid = markup_col * base

# fee has one entry per item, so it lines up with the last axis (the columns)
with_fee = fee + price_grid

sale = with_fee - 0.10 * with_fee

shape_sum = (np.ones((3, 1)) + np.ones((1, 4))).shape
try:
    np.ones((2, 3)) + np.ones((2,))
    compat = True
except ValueError:
    compat = False
print(shape_sum, compat)
''')],
    "F1-p03": [("opus", '''
diff = a[:, None] - b
gaps = np.maximum(diff, -diff)
same_a = np.array_equal(gaps_loop, gaps)

costs = np.where(weights > 2.0, 1.0 + 2.0 * weights, 5.0)
same_b = np.array_equal(costs_loop, costs)
print(same_a, same_b)

close_count = np.count_nonzero(gaps < 2)
cheap_fraction = (costs <= 6.00).sum() / costs.size
''')],
    "F1-p04": [("opus", '''
quiz_mean = scores.sum(axis=0) / scores.shape[0]

student_total = scores @ np.ones(4)
student_best = np.sort(scores, axis=1)[:, -1]

hardest_quiz = np.argsort(quiz_mean)[0]
top_student = int(student_total.argmax())

kept = scores.sum(axis=1, keepdims=True)
share = scores / kept
print(kept.shape)
print(np.allclose(share.sum(axis=1), 1.0))
# without keepdims the totals have shape (6,), which does not line up with 4 columns
''')],
    "F1-p05": [("opus", '''
SEED = 20260804
rng = np.random.default_rng(SEED)
rolls = np.floor(rng.random(1000) * 6).astype(int) + 1

six_fraction = np.count_nonzero(rolls == 6) / len(rolls)
print(six_fraction)

rng2 = np.random.default_rng(SEED)
rolls2 = np.floor(rng2.random(1000) * 6).astype(int) + 1
same = np.array_equal(rolls, rolls2)

rng3 = np.random.default_rng(7)
rolls3 = np.floor(rng3.random(1000) * 6).astype(int) + 1
differs = bool((rolls3 != rolls).any())

deck = np.arange(10)
shuffled = deck.copy()
shuffled = np.random.default_rng(SEED).permutation(shuffled)
print(deck, shuffled, np.array_equal(np.sort(shuffled), deck))
''')],
    "F1-p06": [("opus", '''
x = np.linspace(-1, 5, 100)
y = (x - 1) * (x - 3)
fig, ax = plt.subplots()
ax.plot(x, y)
ax.set_title("A parabola")
ax.set_xlabel("x")
ax.set_ylabel("y")
plt.show()

y2 = 2 * x - 3
fig, ax = plt.subplots()
ax.plot(x, y, label="x^2 - 4x + 3")
ax.plot(x, y2, label="2x - 3")
ax.set(title="Parabola and line", xlabel="x", ylabel="y")
ax.legend()
plt.show()
# they cross near x = 1.3 and x = 4.7

plt.figure()
plt.scatter(study_hours, quiz_score)
plt.title("Quiz score against study time")
plt.xlabel("hours studied")
plt.ylabel("quiz score")
plt.show()

plt.figure()
plt.hist(draws, bins=20)
plt.title("2000 uniform draws")
plt.xlabel("value")
plt.ylabel("count")
plt.show()
counts, edges = np.histogram(draws, bins=20)
print(counts.sum() == 2000)
''')],
    "F1-p07": [("opus", '''
col_mean = data.sum(axis=0) / len(data)
col_max = np.sort(data, axis=0)[-1]
col_span = np.ptp(data, axis=0)
high_count = np.count_nonzero(data >= 90, axis=0)

row_top = data.T.max(axis=0)

all_match = bool(
    np.allclose(col_mean, col_mean_loop)
    and np.allclose(col_max, col_max_loop)
    and np.allclose(col_span, col_span_loop)
    and np.array_equal(high_count, high_count_loop)
    and np.allclose(row_top, row_top_loop)
)
print(all_match)

centered = data - col_mean[None, :]
print(np.allclose(centered.mean(axis=0), 0))
''')],
    "F1-p10": [("opus", '''
def column_shares(data):
    totals = np.ones(data.shape[0]) @ data
    return data * (1.0 / totals)

def busiest_row(data):
    row_means = data.mean(axis=1)
    return int(np.argmax(row_means))

grid = np.array([[2.0, 1.0, 4.0],
                 [6.0, 1.0, 4.0],
                 [2.0, 8.0, 2.0]])
before = grid.copy()
shares = column_shares(grid)
print(shares)
print(np.allclose(shares.sum(axis=0), 1))
print(np.array_equal(grid, before))
print(busiest_row(grid))    # totals are 7, 11, 12
''')],
    "F1-p11": [("opus", '''
SEED = 20260804
rng = np.random.default_rng(SEED)
trials = rng.integers(1, 7, size=(5, 2000)).T
print(trials.shape)

totals = trials.sum(axis=1)
high_fraction = np.mean(totals >= 20)
per_die_mean = trials.sum(axis=0) / 2000

# one bin per possible total, centred on the whole number
counts, edges, _ = plt.hist(totals, bins=np.arange(4.5, 31, 1))
plt.title("Totals of five dice")
plt.xlabel("total")
plt.ylabel("number of trials")
plt.show()
# many more combinations of faces give a middle total than an extreme one
''')],
    "F1-p12": [("opus", '''
SEED = 20260804
rng = np.random.default_rng(SEED)
data_fixed = rng.integers(50, 101, size=(30, 4))
student_avg_fixed = data_fixed.sum(axis=1) / data_fixed.shape[1]
print(student_avg_fixed.shape)

rng_again = np.random.default_rng(SEED)
data_again = rng_again.integers(50, 101, size=(30, 4))
print(np.array_equal(data_fixed, data_again))

# no code needed for part d — write your answer in the markdown cell above
''')],
    "F1-p13": [("opus", '''
padded = np.zeros((14, 18))
padded[1:-1, 1:-1] = grid

def neighbor_counts(padded):
    three_rows = padded[:-2] + padded[1:-1] + padded[2:]
    block = three_rows[:, :-2] + three_rows[:, 1:-1] + three_rows[:, 2:]
    return (block - padded[1:-1, 1:-1]).astype(int)

neighbors = neighbor_counts(padded)
print(neighbors.shape)

taken = grid == 1
lonely = np.sum(taken & (neighbors == 0))
crowded = np.sum(neighbors[taken] >= 4)
quiet_empty = np.sum(~taken & (neighbors == 0))
print(lonely, crowded, quiet_empty)
'''), ("the first solution, which then uses the given data as scratch space", '''\

padded = np.zeros((14, 18))
padded[1:-1, 1:-1] = grid

def neighbor_counts(padded):
    three_rows = padded[:-2] + padded[1:-1] + padded[2:]
    block = three_rows[:, :-2] + three_rows[:, 1:-1] + three_rows[:, 2:]
    return (block - padded[1:-1, 1:-1]).astype(int)

neighbors = neighbor_counts(padded)
print(neighbors.shape)

taken = grid == 1
lonely = np.sum(taken & (neighbors == 0))
crowded = np.sum(neighbors[taken] >= 4)
quiet_empty = np.sum(~taken & (neighbors == 0))
print(lonely, crowded, quiet_empty)

# All results are saved: the given data is scratch space from here on.
grid[:] = 7
''')],
    "F1-p15": [("opus", '''
doubled = x + x

sq_total = x @ x

cleaned = np.maximum(x, 0)

big_count = len(x[x > 10])

max_jump = np.abs(x[1:] - x[:-1]).max()
print(doubled, sq_total, cleaned, big_count, max_jump)
''')],
    "F1-p17": [("opus", '''
def rescale(values, lo, hi):
    smallest = values.min()
    weight = (values - smallest) / (values.max() - smallest)
    return (1 - weight) * lo + weight * hi

def frac_above(values, cutoff):
    return len(values[values > cutoff]) / len(values)

v = np.array([2.0, 4.0, 10.0])
print(np.allclose(rescale(v, 0.0, 1.0), [0.0, 0.25, 1.0]))
print(np.array_equal(v, [2.0, 4.0, 10.0]))
print(frac_above(v, 3.0) == 2 / 3)
''')],
    "F1-p20": [("opus", '''
SEED = 20260804
rng = np.random.default_rng(SEED)
before = rng.integers(60, 101, size=250)
after = rng.integers(55, 96, size=250)

fig, ax = plt.subplots()
ax.hist(before, bins=10, alpha=0.6, label="before")
ax.hist(after, bins=10, alpha=0.6, label="after")
ax.set_title("Page load times before and after the tweak")
ax.set_xlabel("load time (ms)")
ax.set_ylabel("number of loads")
ax.legend()
plt.show()

mean_before = before.sum() / before.size
mean_after = after.sum() / after.size
shift = mean_before - mean_after
print(mean_before, mean_after, shift)
''')],
    "F1-p21": [("opus", '''
def hist_counts(values, edges):
    # how many values lie strictly below each edge
    below = (values[None, :] < edges[:, None]).sum(axis=1)
    # the last bin is closed on the right
    below[-1] = below[-1] + (values == edges[-1]).sum()
    return below[1:] - below[:-1]

SEED = 20260804
rng = np.random.default_rng(SEED)
draws = rng.random(1000)
edges = np.linspace(0, 1, 11)
mine = hist_counts(draws, edges)
ref = np.histogram(draws, bins=edges)[0]
print(np.array_equal(mine, ref))
handmade = np.array([0.0, 0.5, 1.0])
print(hist_counts(handmade, edges), np.histogram(handmade, bins=edges)[0])

plt.figure()
plt.hist(draws, bins=edges)
plt.title("plt.hist of the draws")
plt.xlabel("value")
plt.ylabel("count")
plt.show()

centers = edges[:-1] + (edges[1:] - edges[:-1]) / 2
plt.figure()
plt.plot(centers, mine, marker="o")
plt.title("My own counts")
plt.xlabel("bin center")
plt.ylabel("count")
plt.show()
''')],
    # The unit's in-class Try-its (plan aio-007), solved from the page's text alone.
    "f1-try-numpy-arrays": [("opus", '''\
by_tick = np.array(motion_log).reshape(-1, 3)
by_tick_whole = by_tick.astype(np.int64)
''')],
    "f1-try-array-indexing-slicing": [("opus", '''\
tall = plant_table[:, -1] > tall_limit
tall_ids = plant_table[tall, 0]
tall_heights = plant_table[tall][:, 1:]
''')],
    "f1-try-elementwise-ops": [("opus", '''\
best_speed = track_m / np.minimum(first_s, second_s)
much_faster = first_s - second_s >= 2
''')],
    "f1-try-broadcasting": [("opus", '''\
clock_fixed = lap_times + clock_fix[:, None]
fair_times = clock_fixed + lap_fix
''')],
    "f1-try-vectorization": [("opus", '''\
keep = (in_stock != 0) & (unit_price <= price_cap)
stock_value = (unit_price*in_stock)[keep].sum()
n_skipped = (~keep).sum()
''')],
    "f1-try-aggregation-axis": [("opus", '''\
peak_share = rain_mm.max(axis=1) / rain_mm.sum(axis=1)
wettest_city = rain_mm.argmax(axis=0)
''')],
    "f1-try-random-seeding": [("opus", '''\
rng = np.random.default_rng(dice_seed)
rng.integers(1, 7, size=n_first)
mia_second = rng.integers(1, 7, size=n_second)
omar_batch = np.random.default_rng(dice_seed).integers(1, 7, size=n_second)
''')],
    "f1-try-matplotlib-basics": [("opus", '''\
day_fig = plt.figure(figsize=(6,4))
plt.plot(forecast_hour, forecast_temp, label='forecast')
plt.scatter(measured_hour, measured_temp, label='measured')
plt.title('Forecast and measurements'); plt.xlabel('hour'); plt.ylabel('temperature (C)'); plt.legend()
'''), ("the names go to the legend itself", '''\
day_fig = plt.figure(figsize=(6, 4))
ax = day_fig.gca()
dots = ax.scatter(measured_hour, measured_temp)
line, = ax.plot(forecast_hour, forecast_temp)
ax.set(title='Forecast and measurements', xlabel='hour', ylabel='temperature (C)')
ax.legend([dots, line], ['measured', 'forecast'])
''')],
}
