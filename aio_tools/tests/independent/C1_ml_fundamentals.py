"""Independent solutions of C1-ml-fundamentals, written from the statements and lessons alone."""

SOLUTIONS = {
    "C1-p02": [("opus", '''\
gen = np.random.default_rng(20260804)
idx = gen.permutation(16)
train_idx, test_idx = idx[:12], idx[12:]

X_train = X[train_idx]
y_train = y[train_idx]
X_test = X[test_idx]
y_test = y[test_idx]

print(X_train.shape, y_train.shape, X_test.shape, y_test.shape)

for value, label in zip(X_test, y_test):
    original = y[np.where(X == value)[0][0]]
    print(value, label, original)
    assert label == original
''')],
    "C1-p03": [("opus", '''\
from collections import Counter

table = {}
for length, label in zip(X_train, y_train):
    table[length] = label
common = Counter(y_train.tolist()).most_common(1)[0][0]


def memorize(lengths):
    return np.array([table.get(v, common) for v in lengths])


mem_train_acc = (memorize(X_train) == y_train).mean()
mem_test_acc = (memorize(X_test) == y_test).mean()
print("memorizer", mem_train_acc, mem_test_acc)

lengths = sorted(X_train)
t, thr_train_acc = None, 0.0
for left, right in zip(lengths, lengths[1:]):
    mid = (left + right) / 2
    acc = np.mean((X_train >= mid) == (y_train == 1))
    if acc >= thr_train_acc:
        t, thr_train_acc = mid, acc

thr_test_acc = np.mean((X_test >= t) == (y_test == 1))
print("threshold", t, thr_train_acc, thr_test_acc)
''')],
    "C1-p04": [("opus", '''\
actual = y_true == 1
called = y_pred == 1

TP = np.sum(actual & called)
FP = np.sum(~actual & called)
FN = np.sum(actual & ~called)
TN = np.sum(~actual & ~called)

accuracy = (TP + TN) / (TP + FP + FN + TN)
precision = TP / (TP + FP)
recall = TP / (TP + FN)
print(TP, FP, FN, TN)
print(accuracy, precision, recall)
''')],
    "C1-p05": [("opus", '''\
acc_a = float(np.mean(pred_a == y_true))
recall_a = float(np.sum(pred_a * y_true) / np.sum(y_true))

tp = np.sum(pred_b * y_true)
fp = np.sum(pred_b) - tp
fn = np.sum(y_true) - tp

acc_b = 1 - (fp + fn) / len(y_true)
precision_b = tp / (tp + fp)
recall_b = tp / (tp + fn)
f1_b = 2 * tp / (2 * tp + fp + fn)
print("A:", acc_a, recall_a)
print("B:", acc_b, precision_b, recall_b, f1_b)
''')],
    "C1-p06": [("opus", '''\
right = np.diag(C)
called = C.sum(axis=0)
actual = C.sum(axis=1)

prec_per_class = right / called
rec_per_class = right / actual
f1_per_class = 2 * right / (called + actual)
macro_f1 = f1_per_class.sum() / 3

print("precision", prec_per_class)
print("recall", rec_per_class)
print("f1", f1_per_class)
print("macro f1", macro_f1)
''')],
    "C1-p10": [("opus", '''\
def confusion_counts(y_true, y_pred):
    TP = int(np.sum((y_true == 1) & (y_pred == 1)))
    FP = int(np.sum(y_pred == 1)) - TP
    FN = int(np.sum(y_true == 1)) - TP
    TN = len(y_true) - TP - FP - FN
    return TP, FP, FN, TN


def precision_recall_f1(y_true, y_pred):
    TP, FP, FN, _ = confusion_counts(y_true, y_pred)
    return TP / (TP + FP), TP / (TP + FN), 2 * TP / (2 * TP + FP + FN)


for true, pred in [(y_true_a, y_pred_a), (y_true_b, y_pred_b)]:
    print(confusion_counts(true, pred), precision_recall_f1(true, pred))
''')],
    "C1-p11": [("opus", '''\
def my_macro_f1(cm):
    hits = np.diag(cm)
    precision = hits / np.sum(cm, axis=0)
    recall = hits / np.sum(cm, axis=1)
    return float(np.mean(2 / (1 / precision + 1 / recall)))


for table in (C3, C4, C2):
    print(my_macro_f1(table))
''')],
    "C1-p13": [("opus", '''\
C = np.bincount(3 * y_true + y_pred, minlength=9).reshape(3, 3)
print(C)

hits = C.diagonal()
overall_accuracy = hits.sum() / C.sum()
f1_per_class = 2 * hits / (C.sum(axis=0) + C.sum(axis=1))
macro_f1 = f1_per_class.mean()
print(overall_accuracy, f1_per_class, macro_f1)
''')],
    "C1-p14": [("opus", '''\
readings = np.sort(X_train)
thresholds = readings[:-1] + np.diff(readings) / 2

flags = X_train[None, :] >= thresholds[:, None]
is_fault = y_train == 1
tp = np.sum(flags & is_fault[None, :], axis=1)
n_flagged = flags.sum(axis=1)

precisions = np.where(n_flagged > 0, tp / np.maximum(n_flagged, 1), 0.0)
recalls = tp / is_fault.sum()
f1s = 2 * tp / (n_flagged + is_fault.sum())

# several cutoffs may share the best F1: take the highest of them
best_t = thresholds[np.isclose(f1s, f1s.max())][-1]

test_flags = X_test >= best_t
test_tp = np.sum(test_flags & (y_test == 1))
test_precision = test_tp / test_flags.sum()
test_recall = test_tp / np.sum(y_test == 1)
test_f1 = 2 * test_precision * test_recall / (test_precision + test_recall)
print(best_t, test_precision, test_recall, test_f1)

plt.plot(thresholds, precisions, label="precision")
plt.plot(thresholds, recalls, label="recall")
plt.axvline(best_t, color="gray", linestyle="--", label="best threshold")
plt.xlabel("threshold")
plt.ylabel("score on the training set")
plt.legend()
plt.show()
''')],
    "C1-p16": [("opus", '''\
def seeded_split(X, y, n_train, seed):
    order = np.random.default_rng(seed).permutation(len(X))
    train, test = order[:n_train], order[n_train:]
    return X[train], y[train], X[test], y[test]


first = seeded_split(X, y, n_train=15, seed=20260804)
second = seeded_split(X, y, n_train=15, seed=20260804)
for a, b in zip(first, second):
    print(a.shape, np.array_equal(a, b))
''')],
    "C1-p17": [("opus", '''\
def gap_split(values):
    ordered = np.sort(values)
    cut = np.argmax(np.diff(ordered)) + 1
    group_a, group_b = np.split(ordered, [cut])
    return group_a, group_b


print(gap_split(heights))
print(gap_split(times))
''')],
    "C1-p18": [("opus", '''\
def imbalance_report(y_true, y_pred):
    accuracy = np.mean(y_true == y_pred)
    share = np.mean(y_true)
    baseline_accuracy = max(share, 1 - share)
    tp = np.sum((y_true == 1) & (y_pred == 1))
    recall = tp / np.sum(y_true == 1)
    if tp == 0:
        f1 = 0.0
    else:
        precision = tp / np.sum(y_pred == 1)
        f1 = 2 * precision * recall / (precision + recall)
    return float(accuracy), float(baseline_accuracy), float(recall), float(f1)


print(imbalance_report(y_true, pred_detector))
print(imbalance_report(y_true, pred_silent))
# pred_detector: its recall is 4/6, where the constant rule and pred_silent have 0
''')],
    "C1-p20": [("opus", '''\
X_train, X_test = X[:60], X[60:]
y_train, y_test = y[:60], y[60:]

ordered = np.sort(X_train)
midpoints = (ordered[1:] + ordered[:-1]) / 2


def acc_at(cut, readings, labels):
    return float(np.mean((readings >= cut).astype(int) == labels))


# scan from the largest cutoff down
t = max(midpoints[::-1], key=lambda cut: acc_at(cut, X_train, y_train))
train_acc = acc_at(t, X_train, y_train)
test_acc = acc_at(t, X_test, y_test)
print(t, train_acc, test_acc)
# the two accuracies are close, so this does not look like overfitting

called = (X_test >= t).astype(int)
tp = int(((called == 1) & (y_test == 1)).sum())
test_precision = tp / called.sum()
test_recall = tp / y_test.sum()
test_f1 = 2 * tp / (called.sum() + y_test.sum())
print(test_precision, test_recall, test_f1)
''')],
    "C1-p22": [("opus", '''\
s = np.sort(values)
k = int(np.argmax(np.diff(s))) + 1
print(s[:k], s[k:])

def spread(group):
    return np.sum(np.abs(group - group.mean()))


def best_two_group_split(values):
    s = np.sort(values)
    costs = [spread(s[:k]) + spread(s[k:]) for k in range(1, len(s))]
    k = int(np.argmin(costs)) + 1
    return s[:k], s[k:], float(costs[k - 1])

low, high, cost = best_two_group_split(values)
print(low, high, cost)
''')],
    "C1-p23": [("opus", '''\
def train_test_gap(y_train, pred_train, y_test, pred_test):
    train_acc = float(np.mean(y_train == pred_train))
    test_acc = float(np.mean(y_test == pred_test))
    return train_acc, test_acc, train_acc - test_acc


print(train_test_gap(y_train, pred_train_a, y_test, pred_test_a))
print(train_test_gap(y_train, pred_train_b, y_test, pred_test_b))
# rule A overfits: perfect on the training data, half right on the test data
''')],
    # The unit's in-class Try-its (plan aio-011), solved from the page's text alone.
    "c1-try-clustering-concept": [("opus: which pairs of songs are together", '''\
together_one = prog_one[:, None] == prog_one[None, :]
together_two = prog_two[:, None] == prog_two[None, :]
same_clusters = bool(np.all(together_one == together_two))
'''), ("opus: the numbers match one to one", '''\
pairs = set(zip(prog_one.tolist(), prog_two.tolist()))
same_clusters = len(pairs) == len(set(prog_one.tolist())) == len(set(prog_two.tolist()))
''')],
    "c1-try-train-test-split": [("opus", '''\
met = set(photo_plant[:n_learn].tolist())
fair_photo = np.array([plant not in met for plant in photo_plant[n_learn:].tolist()])
right = photo_sick[n_learn:] == rule_says[n_learn:]
fair_score = right[fair_photo].mean()
'''), ("opus: every test photo against every learning photo", '''\
same_plant = photo_plant[n_learn:, None] == photo_plant[None, :n_learn]
fair_photo = same_plant.sum(axis=1) == 0
right = photo_sick[n_learn:] == rule_says[n_learn:]
fair_score = np.sum(right & fair_photo) / np.sum(fair_photo)
''')],
    "c1-try-overfitting": [("opus", '''\
repeats = rule_answers == typed_label
train_score = repeats.mean(axis=1)
wrong = typed_label != checked_label
overfit_share = repeats[:, wrong].mean(axis=1)
'''), ("opus: one rule at a time, and the share it did not get right", '''\
train_score = np.zeros(len(rule_answers))
overfit_share = np.zeros(len(rule_answers))
wrong = np.where(typed_label != checked_label)[0]
for k, answers in enumerate(rule_answers):
    train_score[k] = np.mean(answers == typed_label)
    overfit_share[k] = 1 - np.mean(answers[wrong] == checked_label[wrong])
''')],
    "c1-try-accuracy-precision-recall": [("opus", '''\
hits = report_recall * n_spam
missed = n_spam - hits
good_blocked = hits / report_precision - hits
report_accuracy = (n_mails - missed - good_blocked) / n_mails
'''), ("opus: all four counts", '''\
TP = n_spam * report_recall
FN = n_spam * (1 - report_recall)
FP = TP * (1 - report_precision) / report_precision
TN = n_mails - TP - FN - FP
good_blocked = FP
report_accuracy = (TP + TN) / (TP + TN + FP + FN)
''')],
    "c1-try-f1-score": [("opus", '''\
def recall_needed(precision, target_f1):
    below = 2 * precision - target_f1
    if below <= 0:
        return -1.0
    recall = target_f1 * precision / below
    return recall if recall <= 1 else -1.0


print(recall_needed(filter_precision, wanted_f1))
'''), ("opus: the best F1 is the one at recall 1", '''\
def recall_needed(precision, target_f1):
    best_f1 = 2 * precision / (precision + 1)
    if target_f1 > best_f1:
        return -1.0
    return 1 / (2 / target_f1 - 1 / precision)


print(recall_needed(filter_precision, wanted_f1))
''')],
    "c1-try-f1-macro": [("opus", '''\
n_classes = len(clear_f1) + 1
smudged_f1 = report_macro * n_classes - clear_f1.sum()
# precision h / said and recall h / real give F1 = 2h / (said + real)
smudged_hits = smudged_f1 * (smudged_said + smudged_real) / 2
'''), ("opus: the gaps to the macro-F1 add up to zero; F1 grows in step with h", '''\
smudged_f1 = report_macro + np.sum(report_macro - clear_f1)
p_one = 1 / smudged_said
r_one = 1 / smudged_real
f1_of_one_hit = 2 * p_one * r_one / (p_one + r_one)
smudged_hits = smudged_f1 / f1_of_one_hit
''')],
    "c1-try-class-imbalance": [("opus", '''\
right = trial_tp + trial_tn
wrong = trial_fp + trial_fn
# the wrong answers stay: they must become the share 1 - ad_accuracy
n_added = wrong / (1 - ad_accuracy) - right - wrong
f1_after = 2 * trial_tp / (2 * trial_tp + trial_fp + trial_fn)
'''), ("opus: the equation for the accuracy, then precision and recall", '''\
total = trial_tp + trial_fn + trial_fp + trial_tn
n_added = (ad_accuracy * total - trial_tp - trial_tn) / (1 - ad_accuracy)
precision = trial_tp / (trial_tp + trial_fp)
recall = trial_tp / (trial_tp + trial_fn)
f1_after = 2 * precision * recall / (precision + recall)
''')],
}
