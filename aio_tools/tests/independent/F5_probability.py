"""Independent solutions of F5-probability, written from the statements and lessons alone."""

SOLUTIONS = {
    "F5-p05": [("opus", '''\
def simulate_sums(n_trials, seed):
    rng = np.random.default_rng(seed)
    dice = rng.integers(1, 7, size=(n_trials, 2))
    return dice[:, 0] + dice[:, 1]

rolled = simulate_sums(100_000, 20260804)
frac_seven = np.count_nonzero(rolled == 7) / rolled.size
print(frac_seven)
'''), ("opus: all first dice, then all second dice", '''\
def simulate_sums(n_trials, seed):
    rng = np.random.default_rng(seed)
    first = rng.integers(1, 7, size=n_trials)
    second = rng.integers(1, 7, size=n_trials)
    return first + second

frac_seven = np.mean(simulate_sums(100_000, 20260804) == 7)
print(frac_seven)
''')],
    "F5-p06": [("opus", '''\
exact_mean = 2 * (1 / 5) + 5 * (1 / 5) + 13 * (1 / 5)

def estimate_mean(n_spins, seed):
    rng = np.random.default_rng(seed)
    sectors = rng.integers(0, len(payouts), size=n_spins)
    return payouts[sectors].sum() / n_spins

est = estimate_mean(200_000, 20260804)
gap = abs(est - exact_mean)
print(exact_mean, est, gap)
''')],
    "F5-p07": [("opus", '''\
def my_variance(values, probs):
    weighted = values * probs
    mean = weighted.sum()
    mean_square = (values * weighted).sum()
    return mean_square - mean * mean

v = my_variance(np.array([1., 3., 7.]), np.array([0.25, 0.5, 0.25]))
print(v)
''')],
    "F5-p08": [("opus", '''\
x = rng.integers(1, 7, size=500_000)
y = np.array([0, 2, 5])[rng.integers(0, 3, size=500_000)]

var_x = np.var(x)
var_y = np.var(y)
var_sum = np.var(x + y)
additivity_gap = abs(var_sum - (var_x + var_y))
print(var_x, var_y, var_sum, additivity_gap)
'''), ("opus: y is drawn before x", '''\
faces = np.array([0, 2, 5])
y = faces[rng.integers(0, 3, size=500_000)]
x = rng.integers(1, 7, size=500_000)

var_x, var_y = x.var(), y.var()
var_sum = (x + y).var()
additivity_gap = abs(var_sum - (var_x + var_y))
print(var_x, var_y, var_sum, additivity_gap)
''')],
    "F5-p09": [("opus", '''\
flips = rng.integers(0, 2, size=(100_000, 40))
sums = np.count_nonzero(flips, axis=1)
z = (sums - sums.mean()) / sums.std()
inside_1sd = np.mean(np.abs(z) <= 1)
inside_2sd = np.mean(np.abs(z) <= 2)
print(inside_1sd, inside_2sd)

fig, ax = plt.subplots()
ax.hist(z, bins=30)
ax.set_title("Standardized sums of 40 coin flips")
ax.set_xlabel("z")
ax.set_ylabel("count")
plt.show()
''')],
    "F5-p10": [("opus", '''\
def my_cov(a, b):
    da = a - np.mean(a)
    db = b - np.mean(b)
    return da @ db / len(a)

def my_cov_shortcut(a, b):
    return np.mean(a * b) - np.mean(a) * np.mean(b)

rng = np.random.default_rng(20260804)
u = rng.integers(1, 7, 100_000)
w = 2*u + rng.integers(0, 3, 100_000)
q = rng.integers(1, 7, 100_000)

cov_uw = my_cov(u, w)
cov_uq = my_cov(u, q)
shortcut_gap = abs(my_cov(u, w) - my_cov_shortcut(u, w))
print(cov_uw, cov_uq, shortcut_gap)
'''), ("opus: the product of the two totals, a whole number far above 2^30", '''\
def my_cov(a, b):
    n = len(a)
    return np.sum((a - np.sum(a) / n) * (b - np.sum(b) / n)) / n

def my_cov_shortcut(a, b):
    n = len(a)
    return np.sum(a * b) / n - np.sum(a) * np.sum(b) / n**2

rng = np.random.default_rng(20260804)
u = rng.integers(1, 7, 100_000)
w = 2*u + rng.integers(0, 3, 100_000)
q = rng.integers(1, 7, 100_000)

cov_uw = my_cov(u, w)
cov_uq = my_cov(u, q)
shortcut_gap = abs(my_cov(u, w) - my_cov_shortcut(u, w))
print(cov_uw, cov_uq, shortcut_gap)
''')],
    "F5-p13": [("opus", '''\
# (a)
mu = values @ probs
var_p = (values - mu) ** 2 @ probs

# (b) the minutes are independent, so means and variances both add
mu_T = 900 * mu
var_T = 900 * var_p

# (c) twenty equally likely slots, shared out in the ratio of the probabilities
SEED = 20260804
rng = np.random.default_rng(SEED)
slots = np.repeat(values, np.round(20 * probs).astype(int))
parcels = slots[rng.integers(0, 20, size=(50_000, 900))]
totals = parcels.sum(axis=1)
sim_mu_T = totals.mean()
sim_var_T = totals.var()

# (d)
mu_gap = abs(mu_T - sim_mu_T)
var_gap = abs(var_T - sim_var_T)
print(mu_T, var_T, sim_mu_T, sim_var_T, mu_gap, var_gap)
''')],
    "F5-p16": [("opus", '''\
temp = rng.normal(15, 8, 2000)
drinks = np.clip(80 - 2.0 * temp + rng.normal(0, 6, 2000), 0, None)
pastries = rng.poisson(30, 2000).astype(float)

def my_cov(a, b):
    return np.mean((a - a.mean()) * (b - b.mean()))

cov_dt = my_cov(drinks, temp)
cov_pt = my_cov(pastries, temp)
print(cov_dt, cov_pt)
''')],
    "F5-p18": [("opus", '''\
a = rng.integers(1, 11, 50_000).astype(float)
b = 3.0 * a + rng.normal(0, 2, 50_000)

def cov(s, t):
    return ((s - s.mean()) * (t - t.mean())).sum() / len(s)

cov_ab = cov(a, b)

order = rng.permutation(len(b))
b_shuffled = b[order]
cov_ab_shuffled = cov(a, b_shuffled)

var_b = cov(b, b)
var_b_shuffled = cov(b_shuffled, b_shuffled)

cov_same_perm = cov(a[order], b_shuffled)
print(cov_ab, cov_ab_shuffled, var_b, var_b_shuffled, cov_same_perm)
''')],
    "F5-p20": [("opus", '''\
both, alarms, failures = 42, 60, 80

shared = gcd(both, alarms)
failed_given_alarm_num = both // shared
failed_given_alarm_den = alarms // shared

shared = gcd(both, failures)
alarm_given_failed_num = both // shared
alarm_given_failed_den = failures // shared
print(failed_given_alarm_num, failed_given_alarm_den, alarm_given_failed_num, alarm_given_failed_den)
''')],
    "F5-p21": [("opus", '''\
def conditional_rate(event, given):
    event = np.asarray(event, dtype=bool)
    given = np.asarray(given, dtype=bool)
    if event.ndim != 1 or event.shape != given.shape:
        raise ValueError("two one-dimensional masks of one shape are needed")
    kept = event[given]
    if kept.size == 0:
        raise ValueError("the condition never holds")
    return np.count_nonzero(kept) / kept.size

def bayes_binary(p_e_given_h, p_h, p_e_given_not_h):
    rates = np.array([p_e_given_h, p_h, p_e_given_not_h], dtype=float)
    if not np.all((rates >= 0) & (rates <= 1)):
        raise ValueError("a rate lies between 0 and 1")
    through_h = p_h * p_e_given_h
    through_not_h = (1 - p_h) * p_e_given_not_h
    evidence = through_h + through_not_h
    if evidence <= 0:
        raise ValueError("the evidence has probability zero")
    return through_h / evidence

empirical_p_rain_given_alert = conditional_rate(rain, alert)
bayes_p_rain_given_alert = bayes_binary(0.80, 0.25, 0.10)
print(empirical_p_rain_given_alert, bayes_p_rain_given_alert)
''')],
    "F5-p24": [("opus", '''\
success_counts = bernoulli_draws.sum(axis=1)
sample_means = success_counts / N
empirical_tail = (np.abs(success_counts - N * P) >= N * EPSILON).mean()

# the bound for the sum: a deviation of N * EPSILON, and N squared widths of 1
squared_widths = N * (1 - 0) ** 2
one_side = np.exp(-2 * (N * EPSILON) ** 2 / squared_widths)
raw_hoeffding = one_side + one_side
theoretical_envelope = np.minimum(raw_hoeffding, 1.0)
print(empirical_tail, raw_hoeffding, theoretical_envelope)
''')],
    "F5-p25": [("opus", '''\
table = np.array([[54, 6], [94, 846]])
need_total, no_need_total = table.sum(axis=1)
alert_total = table[:, 0].sum()

p_need_given_alert = table[0, 0] / alert_total
p_alert_given_need = table[0, 0] / need_total
p_need = need_total / table.sum()
p_alert_given_not_need = table[1, 0] / no_need_total

p_alert = p_alert_given_need * p_need + p_alert_given_not_need * (1 - p_need)
p_need_given_alert_bayes = p_alert_given_need * p_need / p_alert

raw_audit_bound = 2 * np.exp(-2 * N * EPSILON**2)
audit_envelope = min(1.0, raw_audit_bound)

if p_need_given_alert >= 0.35 and audit_envelope <= 0.05:
    decision = "deploy"
else:
    decision = "do_not_deploy"

rng = np.random.default_rng(SEED)
success_counts = rng.binomial(N, p_need_given_alert, size=N_TRIALS)
sample_means = success_counts / N
empirical_audit_tail = (np.abs(success_counts - N * p_need_given_alert) >= N * EPSILON).mean()
print(p_need_given_alert, p_need_given_alert_bayes, audit_envelope, decision, empirical_audit_tail)
''')],
    # The unit's in-class Try-its (plan aio-008), solved from the page's text alone.
    "f5-try-expectation": [("opus: the table of the profit, with the tickets that win nothing", '''\
n_empty = n_tickets - prize_tickets.sum()
won = ((prize_tokens - ticket_price) * prize_tickets).sum()
mean_profit = (won - ticket_price * n_empty) / n_tickets
mean_win = mean_profit + ticket_price
'''), ("opus", '''\
probs = prize_tickets / n_tickets
mean_win = (prize_tokens * probs).sum()
mean_profit = mean_win - ticket_price
''')],
    "f5-try-variance": [("opus", '''\
away = game_pay - (game_pay * game_probs).sum()
pay_spread = np.sqrt((away**2 * game_probs).sum())
p_near = game_probs[np.abs(away) <= pay_spread].sum()
'''), ("opus: the complement, and squares in place of a root", '''\
mu = (game_pay * game_probs).sum()
square = (game_pay - mu)**2
var = (square * game_probs).sum()
pay_spread = var**0.5
p_near = 1 - (game_probs * (square > var)).sum()
''')],
    "f5-try-independence": [("opus", '''\
p_x = joint_probs.sum(axis=1)
p_y = joint_probs.sum(axis=0)
if_indep = p_x[:, None] * p_y[None, :]
are_indep = bool(np.abs(joint_probs - if_indep).max() < 1e-9)
''')],
    "f5-try-variance-of-sums": [("opus", '''\
var_sorting = sorting_sd**2
var_border = border_sd**2
sd_parcel_a = np.sqrt(var_sorting + var_border + var_border)
sd_parcel_b = np.sqrt(var_sorting + 2**2 * var_border)
''')],
    "f5-try-sampling-simulation": [("opus", '''\
solo = 2 * dice.max(axis=2) > dice.sum(axis=2)
p_best = solo.mean()
miss_full = np.abs(solo.mean(axis=1) - p_best).max()
miss_short = np.abs(solo[:, :short_len].mean(axis=1) - p_best).max()
'''), ("opus: counts, and each die in turn against the other two", '''\
a, b, c = dice[:, :, 0], dice[:, :, 1], dice[:, :, 2]
solo = (a > b + c) | (b > a + c) | (c > a + b)
p_best = solo.sum() / (n_studies * study_len)
full = solo.sum(axis=1) / study_len
short = solo[:, :short_len].sum(axis=1) / short_len
miss_full = max(full.max() - p_best, p_best - full.min())
miss_short = max(short.max() - p_best, p_best - short.min())
''')],
    "f5-try-covariance": [("opus: the shortcut", '''\
together = (tea_sold * ice_sold).mean() - tea_sold.mean() * ice_sold.mean()
extra_total = 2 * together
extra_diff = -2 * together
'''), ("opus", '''\
cov = ((tea_sold - tea_sold.mean()) * (ice_sold - ice_sold.mean())).mean()
extra_total = 2 * cov
extra_diff = -extra_total
''')],
    "f5-try-conditional-probability": [("opus", '''\
days = bus_counts.sum(axis=1)
bus_given_weather = bus_counts / days[:, None]
worst_weather = bus_given_weather[:, 2].argmax()
''')],
    "f5-try-bayes-rule": [("opus", '''\
routes = made_share * fault_rate
p_faulty = routes.sum()
made_by = routes / p_faulty
''')],
    "f5-try-hoeffding-inequality": [("opus: the form for different widths", '''\
squared_widths = panel_sizes * (score_high - score_low)**2
high_bounds = np.exp(-2.0 * (panel_sizes * mean_margin)**2 / squared_widths)
smallest_panel = panel_sizes[high_bounds <= risk_limit].min()
'''), ("opus", '''\
width = score_high - score_low
high_bounds = np.exp(-2.0 * panel_sizes * mean_margin**2 / width**2)
smallest_panel = panel_sizes[np.argmax(high_bounds <= risk_limit)]
''')],
}
