"""Independent solutions of C11-competition-craft, written from the statements and lessons alone.

The second solution of an item takes another route: arrays in place of tables, another tie rule in code,
metrics from counts, one shared flow. Where a prediction function takes "any length", it also answers
for a table without rows, which scikit-learn itself refuses.
"""

SOLUTIONS = {
    "C11-p05": [("opus", '''\
X = df[FEATURES]
y = df["outcome"].to_numpy()
pipe = Pipeline([("scaler", StandardScaler()),
                 ("knn", KNeighborsClassifier(n_neighbors=5))])
pipe.fit(X, y)


def predict_labels(X_test):
    return pd.Series(pipe.predict(X_test), index=X_test.index)


probe = X.iloc[200:225]
out = predict_labels(probe)
contract_ok = bool(isinstance(out, pd.Series) and len(out) == len(probe)
                   and out.index.equals(probe.index) and set(out.unique()) <= set(np.unique(y)))
'''), ("opus", '''\
X = df.drop(columns="outcome")
y = np.array(df["outcome"])
pipe = Pipeline(steps=[("scaler", StandardScaler()), ("knn", KNeighborsClassifier(n_neighbors=5))]).fit(X, y)


def predict_labels(X_test):
    # "any length" taken to the letter: scikit-learn refuses a table without rows
    if len(X_test) == 0:
        return pd.Series([], index=X_test.index, dtype=object)
    result = pd.Series(pipe.predict(X_test), name="outcome")
    result.index = X_test.index
    return result


probe = X.iloc[200:225]
answer = predict_labels(probe)
checks = [type(answer) is pd.Series, answer.shape == (25,), list(answer.index) == list(probe.index),
          bool(answer.isin(np.unique(y)).all())]
contract_ok = all(checks)
''')],
    "C11-p06": [("opus", '''\
def make_carve():
    return train_test_split(X, y, test_size=150, random_state=SEED, stratify=y)


X_tr, X_val, y_tr, y_val = make_carve()
labels, counts = np.unique(y_val, return_counts=True)
val_counts = {str(label): int(count) for label, count in zip(labels, counts)}
_, X_val_2, _, y_val_2 = make_carve()
carve_identical = bool(X_val.index.equals(X_val_2.index) and (y_val == y_val_2).all())
_, X_one, _, _ = train_test_split(X, y, test_size=150, random_state=1, stratify=y)
_, X_two, _, _ = train_test_split(X, y, test_size=150, random_state=2, stratify=y)
seed_matters = not X_one.index.equals(X_two.index)
'''), ("opus", '''\
def carve_with(seed):
    return train_test_split(X, y, test_size=150, random_state=seed, stratify=y)


def make_carve():
    X_tr, X_val, y_tr, y_val = carve_with(SEED)
    return X_tr, X_val, y_tr, y_val


first, second = make_carve(), make_carve()
val_counts = {}
for label in first[3]:
    val_counts[label] = val_counts.get(label, 0) + 1
carve_identical = first[1].index.equals(second[1].index) and np.array_equal(first[3], second[3])
seed_matters = list(carve_with(1)[1].index) != list(carve_with(2)[1].index)
''')],
    "C11-p07": [("opus", '''\
s_true, t_true = y_true == "struggles", y_true == "thrives"
s_pred, t_pred = y_pred == "struggles", y_pred == "thrives"
C = np.array([[np.sum(s_true & s_pred), np.sum(s_true & t_pred)],
              [np.sum(t_true & s_pred), np.sum(t_true & t_pred)]])
tp = np.diag(C)
prec = tp / C.sum(axis=0)
rec = tp / C.sum(axis=1)
f1 = 2 * prec * rec / (prec + rec)
f1_macro = float(f1.mean())
acc = float(np.mean(y_true == y_pred))
'''), ("opus", '''\
classes = np.array(["struggles", "thrives"])
actual = y_true[:, None] == classes        # (n, 2) masks, one column per class
predicted = y_pred[:, None] == classes
C = np.sum(actual[:, :, None] & predicted[:, None, :], axis=0)
tp = np.sum(actual & predicted, axis=0)
fp = np.sum(~actual & predicted, axis=0)
fn = np.sum(actual & ~predicted, axis=0)
prec = tp / (tp + fp)
rec = tp / (tp + fn)
f1 = 2 * tp / (2 * tp + fp + fn)           # the same number without precision and recall
f1_macro = f1.sum() / 2
acc = tp.sum() / len(y_true)
''')],
    "C11-p08": [("opus", '''\
X_tr, X_val, y_tr, y_val = train_test_split(X, y, test_size=150, random_state=SEED, stratify=y)


def scaled_knn(k):
    return Pipeline([("scaler", StandardScaler()),
                     ("knn", KNeighborsClassifier(n_neighbors=k))])


scores = []
for k in ks:
    model = scaled_knn(int(k)).fit(X_tr, y_tr)
    scores.append(f1_score(y_val, model.predict(X_val), average="macro"))
val_f1s = np.array(scores)
best_k = int(ks[np.argmax(val_f1s)])       # argmax takes the first of equal scores
final_pipe = scaled_knn(best_k).fit(X, y)


def predict_labels(X_test):
    return pd.Series(final_pipe.predict(X_test), index=X_test.index)


probe = X.iloc[350:390]
out = predict_labels(probe)
contract_ok = bool(isinstance(out, pd.Series) and len(out) == len(probe)
                   and out.index.equals(probe.index) and set(out.unique()) <= set(np.unique(y)))
'''), ("opus", '''\
parts = train_test_split(X, y, test_size=150, random_state=SEED, stratify=y)
val_f1s = np.zeros(len(ks))
best_k, best_score = None, -1.0
for i, k in enumerate(ks.tolist()):
    # plain arrays in, so the pipeline never sees column names
    trial = Pipeline([("scale", StandardScaler()), ("knn", KNeighborsClassifier(k))])
    trial.fit(parts[0].to_numpy(), parts[2])
    val_f1s[i] = f1_score(parts[3], trial.predict(parts[1].to_numpy()), average="macro")
    if val_f1s[i] > best_score:
        best_k, best_score = k, val_f1s[i]

shipped = Pipeline([("scale", StandardScaler()), ("knn", KNeighborsClassifier(best_k))])
shipped.fit(X.to_numpy(), y)


def predict_labels(X_test):
    if X_test.shape[0] == 0:
        return pd.Series([], index=X_test.index, dtype=object)
    return pd.Series(data=shipped.predict(X_test[FEATURES].to_numpy()), index=X_test.index)


probe = X.iloc[350:390]
labels = predict_labels(probe)
contract_ok = (isinstance(labels, pd.Series) and len(labels) == 40
               and labels.index.equals(probe.index) and set(labels) <= set(y))
''')],
    "C11-p09": [("opus", '''\
X_work, X_sim, y_work, y_sim = train_test_split(X, y, test_size=200, random_state=SEED, stratify=y)
X_tr, X_val, y_tr, y_val = train_test_split(X_work, y_work, test_size=100, random_state=SEED,
                                            stratify=y_work)
val_f1s = np.empty(5)
for i, k in enumerate(ks):
    pipe = Pipeline([("scaler", StandardScaler()),
                     ("knn", KNeighborsClassifier(n_neighbors=int(k)))])
    pipe.fit(X_tr, y_tr)
    val_f1s[i] = f1_score(y_val, pipe.predict(X_val), average="macro")
best_k = int(ks[val_f1s.argmax()])
final = Pipeline([("scaler", StandardScaler()),
                  ("knn", KNeighborsClassifier(n_neighbors=best_k))]).fit(X_work, y_work)
rehearsal_f1 = float(f1_score(y_sim, final.predict(X_sim), average="macro"))
optimism_gap = float(val_f1s.max() - rehearsal_f1)
'''), ("opus", '''\
def macro_f1(actual, predicted):
    """Macro-F1 from the counts; labels of both classes always occur here."""
    per_class = []
    for label in np.unique(actual):
        tp = np.sum((actual == label) & (predicted == label))
        per_class.append(2 * tp / (np.sum(actual == label) + np.sum(predicted == label)))
    return float(np.mean(per_class))


def fitted(k, rows, labels):
    return Pipeline([("s", StandardScaler()), ("n", KNeighborsClassifier(n_neighbors=k))]).fit(rows, labels)


X_work, X_sim, y_work, y_sim = train_test_split(X, y, test_size=200, random_state=SEED, stratify=y)
fit_rows, val_rows, fit_labels, val_labels = train_test_split(
    X_work, y_work, test_size=100, random_state=SEED, stratify=y_work)
val_f1s = np.array([macro_f1(val_labels, fitted(k, fit_rows, fit_labels).predict(val_rows))
                    for k in ks.tolist()])
best_k = min(k for k, score in zip(ks.tolist(), val_f1s) if score == val_f1s.max())
rehearsal_f1 = macro_f1(y_sim, fitted(best_k, X_work, y_work).predict(X_sim))
optimism_gap = val_f1s.max() - rehearsal_f1
''')],
    "C11-p10": [("opus", '''\
def run_experiment():
    perm = np.random.default_rng(SEED).permutation(len(df))
    val_idx, tr_idx = perm[:150], perm[150:]
    pipe = Pipeline([("scaler", StandardScaler()),
                     ("knn", KNeighborsClassifier(n_neighbors=7))])
    pipe.fit(X.iloc[tr_idx], y[tr_idx])
    preds = pipe.predict(X.iloc[val_idx])
    return f1_score(y[val_idx], preds, average="macro"), preds


f1_a, preds_a = run_experiment()
f1_b, preds_b = run_experiment()
deterministic = bool(f1_a == f1_b and (preds_a == preds_b).all())
'''), ("opus", '''\
def run_experiment():
    rng = np.random.default_rng(seed=SEED)
    order = rng.permutation(len(df))
    shuffled, labels = X.to_numpy()[order], y[order]
    pipe = Pipeline([("scaler", StandardScaler()), ("knn", KNeighborsClassifier(n_neighbors=7))])
    preds = pipe.fit(shuffled[150:], labels[150:]).predict(shuffled[:150])
    return f1_score(labels[:150], preds, average="macro"), preds


f1_a, preds_a = run_experiment()
f1_b, preds_b = run_experiment()
deterministic = f1_a == f1_b and (preds_a == preds_b).all()
''')],
    "C11-p13": [("opus", '''\
FEATURES = [c for c in df.columns if c != "outcome"]
X = df[FEATURES]
y = df["outcome"].to_numpy()
class_counts = {label: int(count) for label, count in df["outcome"].value_counts().items()}

X_tr, X_val, y_tr, y_val = train_test_split(X, y, test_size=150, random_state=SEED, stratify=y)


def scaled_knn(k):
    return Pipeline([("scaler", StandardScaler()),
                     ("knn", KNeighborsClassifier(n_neighbors=k))])


base_preds = scaled_knn(5).fit(X_tr, y_tr).predict(X_val)
val_f1_base = float(f1_score(y_val, base_preds, average="macro"))

C_val = confusion_matrix(y_val, base_preds)
tp = np.diag(C_val)
prec = tp / C_val.sum(axis=0)
rec = tp / C_val.sum(axis=1)
per_class = 2 * prec * rec / (prec + rec)
weaker_class = str(np.unique(y)[per_class.argmin()])

val_f1s = np.array([f1_score(y_val, scaled_knn(int(k)).fit(X_tr, y_tr).predict(X_val), average="macro")
                    for k in ks])
best_k = int(ks[val_f1s.argmax()])
final_pipe = scaled_knn(best_k).fit(X, y)


def predict_labels(X_test):
    return pd.Series(final_pipe.predict(X_test), index=X_test.index)


probe = X.iloc[100:140]
out = predict_labels(probe)
contract_ok = bool(isinstance(out, pd.Series) and len(out) == len(probe)
                   and out.index.equals(probe.index) and set(out.unique()) <= set(np.unique(y)))
'''), ("opus", '''\
X = df.drop(columns=["outcome"])
y = df["outcome"].values
class_counts = {"struggles": int((y == "struggles").sum()), "thrives": int((y == "thrives").sum())}

X_train, X_hold, y_train, y_hold = train_test_split(
    X, y, test_size=150, random_state=SEED, stratify=y)
predictions = {}
for k in ks.tolist():
    recipe = Pipeline([("z", StandardScaler()), ("near", KNeighborsClassifier(n_neighbors=k))])
    predictions[k] = recipe.fit(X_train, y_train).predict(X_hold)
val_f1s = np.array([f1_score(y_hold, guess, average="macro") for guess in predictions.values()])
val_f1_base = float(val_f1s[0])            # the baseline is the first k of the sweep

C_val = confusion_matrix(y_hold, predictions[5], labels=["struggles", "thrives"])
(ss, st), (ts, tt) = C_val.tolist()
f1_struggles = 2 * ss / (2 * ss + st + ts)
f1_thrives = 2 * tt / (2 * tt + st + ts)
weaker_class = "struggles" if f1_struggles < f1_thrives else "thrives"

best_k = int(ks[val_f1s == val_f1s.max()].min())
recipe = Pipeline([("z", StandardScaler()), ("near", KNeighborsClassifier(n_neighbors=best_k))])
recipe.fit(X, y)


def predict_labels(X_test):
    if len(X_test) == 0:
        return pd.Series([], index=X_test.index, dtype=object)
    return pd.Series(recipe.predict(X_test), index=X_test.index)


probe = X.iloc[100:140]
shipped = predict_labels(probe)
contract_ok = all([isinstance(shipped, pd.Series), len(shipped) == len(probe),
                   shipped.index.equals(probe.index), bool(np.isin(shipped, y).all())])
''')],
    "C11-p14": [("opus", '''\
dead_cells = [3, 6, 8]


def signal_knn(k):
    return Pipeline([("scaler", StandardScaler()),
                     ("knn", KNeighborsClassifier(n_neighbors=k))])


X_tr, X_val, y_tr, y_val = train_test_split(X, y, test_size=150, random_state=SEED, stratify=y)
val_f1s = np.array([
    f1_score(y_val, signal_knn(int(k)).fit(X_tr[SIGNAL], y_tr).predict(X_val[SIGNAL]), average="macro")
    for k in ks])
best_k = int(ks[np.argmax(val_f1s)])
final_pipe = signal_knn(best_k).fit(X[SIGNAL], y)


def predict_labels(X_test):
    return pd.Series(final_pipe.predict(X_test[SIGNAL]), index=X_test.index)


probe = X.iloc[250:290]
out = predict_labels(probe)
contract_ok = bool(isinstance(out, pd.Series) and len(out) == len(probe)
                   and out.index.equals(probe.index) and set(out.unique()) <= set(np.unique(y)))


def run_submission():
    X_all = df[FEATURES]
    y_all = df["outcome"].to_numpy()
    X_a, X_b, y_a, y_b = train_test_split(X_all, y_all, test_size=150, random_state=SEED, stratify=y_all)
    scores = []
    for k in ks:
        model = signal_knn(int(k)).fit(X_a[SIGNAL], y_a)
        scores.append(f1_score(y_b, model.predict(X_b[SIGNAL]), average="macro"))
    chosen = int(ks[np.argmax(scores)])
    model = signal_knn(chosen).fit(X_all[SIGNAL], y_all)

    def predict_labels(X_test):
        return pd.Series(model.predict(X_test[SIGNAL]), index=X_test.index)

    return chosen, scores[-1], predict_labels(X_all.iloc[250:290]).to_numpy()


run_a, run_b = run_submission(), run_submission()
audit_ok = bool(run_a[0] == run_b[0] and run_a[1] == run_b[1] and (run_a[2] == run_b[2]).all())
'''), ("opus", '''\
dead_cells = sorted([8, 6, 3])


def whole_flow():
    """Everything from the table to the shipped function, in names of its own."""
    table = df[SIGNAL]
    labels = df["outcome"].to_numpy()
    fit_rows, val_rows, fit_labels, val_labels = train_test_split(
        table, labels, test_size=150, random_state=SEED, stratify=labels)
    scores = np.zeros(ks.shape)
    for i, k in enumerate(ks.tolist()):
        pipe = Pipeline([("sc", StandardScaler()), ("nn", KNeighborsClassifier(n_neighbors=k))])
        pipe.fit(fit_rows, fit_labels)
        scores[i] = f1_score(val_labels, pipe.predict(val_rows), average="macro")
    k_star = min(ks[scores == scores.max()].tolist())
    last = Pipeline([("sc", StandardScaler()), ("nn", KNeighborsClassifier(n_neighbors=k_star))])
    last.fit(table, labels)

    def predict(X_test):
        if len(X_test) == 0:
            return pd.Series([], index=X_test.index, dtype=object)
        return pd.Series(last.predict(X_test.loc[:, SIGNAL]), index=X_test.index)

    return scores, k_star, predict


val_f1s, best_k, predict_labels = whole_flow()

probe = X.iloc[250:290]
shipped = predict_labels(probe)
contract_ok = (isinstance(shipped, pd.Series) and len(shipped) == len(probe)
               and shipped.index.equals(probe.index) and set(shipped.unique()) <= set(np.unique(y)))


def run_submission():
    scores, k_star, predict = whole_flow()
    return (k_star, scores[-1], predict(probe).to_numpy())


once = run_submission()
again = run_submission()
audit_ok = once[0] == again[0] and once[1] == again[1] and np.array_equal(once[2], again[2])
''')],
    "C11-p15": [("opus", '''\
cell_plan = [
    ("text", "Approach and Intuition of the scaled 9-NN recipe"),
    ("code", "imports, data and the fitted pipeline"),
    ("code", "the executable predict_labels and its contract checks"),
    ("text", "fenced python excerpt of predict_labels"),
    ("text", "accuracy in display math, and how it follows from the recalls"),
    ("code", "write p15_contract.csv and check what is in it"),
    ("text", "round policy: Round 1 CPU only, Round 2 Colab L4/GPU permitted"),
]

def predict_labels(X_test):
    word_of_code = np.array(["thrives", "struggles"])
    words = word_of_code[final_model.predict(X_test)]  # R5
    return pd.Series(words, index=X_test.index)  # R4

probe_predictions = predict_labels(probe)
direct_probe_codes = final_model.predict(probe)
stage_trace.append("predict")
contract_checks = {
    "series": isinstance(probe_predictions, pd.Series),
    "length": len(probe_predictions) == len(probe),
    "index": probe_predictions.index.equals(probe.index),
    "vocab": set(probe_predictions.unique()) <= set(np.unique(y)),
}
assert all(contract_checks.values())
assert np.array_equal(probe_predictions.to_numpy() == "struggles", direct_probe_codes == 1)
assert isinstance(final_model, Pipeline)
assert list(final_model.named_steps) == ["scale", "knn"]
assert isinstance(final_model.named_steps["scale"], StandardScaler)
assert isinstance(final_model.named_steps["knn"], KNeighborsClassifier)
assert final_model.named_steps["knn"].n_neighbors == 9
assert int(final_model.named_steps["scale"].n_samples_seen_) == len(X)
assert final_model.named_steps["knn"]._fit_X.shape[0] == len(X)

contract = pd.DataFrame({
    "row_id": probe.index,
    "prediction": probe_predictions.to_numpy(),
    "is_training_label": probe_predictions.isin(np.unique(y)).to_numpy(),
})
contract.to_csv("p15_contract.csv", index=False)
stage_trace.append("package")

saved_contract = pd.read_csv("p15_contract.csv")
assert list(saved_contract.columns) == ["row_id", "prediction", "is_training_label"]
assert len(saved_contract) == 12
assert saved_contract["row_id"].tolist() == probe.index.tolist()
assert saved_contract["prediction"].tolist() == probe_predictions.tolist()
# .isin(values): True for each entry found in values
expected_training_label = saved_contract["prediction"].isin(np.unique(y)).tolist()
assert saved_contract["is_training_label"].tolist() == expected_training_label == [True] * 12
assert stage_trace == ["setup", "predict", "package"]
'''), ("opus", '''\
cell_plan = []
cell_plan.append(("text", "writeup: approach and intuition"))
cell_plan.append(("text", "fenced excerpt"))
cell_plan.append(("text", "formula of the accuracy"))
cell_plan.append(("code", "setup, predict_labels, checks"))
cell_plan.append(("code", "the CSV file and its checks"))
cell_plan.append(("text", "policy declaration"))

def predict_labels(X_test):
    if len(X_test) == 0:
        return pd.Series([], index=X_test.index, dtype=object)
    answers = pd.Series("thrives", index=X_test.index)  # R4
    answers[final_model.predict(X_test) == 1] = "struggles"  # R5
    return answers

probe_predictions = predict_labels(probe)
direct_probe_codes = final_model.predict(probe)
stage_trace.append("predict")
contract_checks = {
    "series": isinstance(probe_predictions, pd.Series),
    "length": len(probe_predictions) == len(probe),
    "index": probe_predictions.index.equals(probe.index),
    "vocab": set(probe_predictions.unique()) <= set(np.unique(y)),
}
assert all(contract_checks.values())
assert np.array_equal(probe_predictions.to_numpy() == "struggles", direct_probe_codes == 1)
assert isinstance(final_model, Pipeline)
assert list(final_model.named_steps) == ["scale", "knn"]
assert isinstance(final_model.named_steps["scale"], StandardScaler)
assert isinstance(final_model.named_steps["knn"], KNeighborsClassifier)
assert final_model.named_steps["knn"].n_neighbors == 9
assert int(final_model.named_steps["scale"].n_samples_seen_) == len(X)
assert final_model.named_steps["knn"]._fit_X.shape[0] == len(X)

table = predict_labels(X.iloc[40:52]).rename_axis("row_id").reset_index(name="prediction")
table["is_training_label"] = [label in set(y) for label in table["prediction"]]
table.to_csv("p15_contract.csv", index=False)
stage_trace.append("package")

saved_contract = pd.read_csv("p15_contract.csv")
assert list(saved_contract.columns) == ["row_id", "prediction", "is_training_label"]
assert len(saved_contract) == 12
assert saved_contract["row_id"].tolist() == probe.index.tolist()
assert saved_contract["prediction"].tolist() == probe_predictions.tolist()
# .isin(values): True for each entry found in values
expected_training_label = saved_contract["prediction"].isin(np.unique(y)).tolist()
assert saved_contract["is_training_label"].tolist() == expected_training_label == [True] * 12
assert stage_trace == ["setup", "predict", "package"]
''')],
    "C11-p17": [("opus", '''\
X_tr, X_val, y_tr, y_val = train_test_split(X, y_code, test_size=150, random_state=SEED, stratify=y_code)
WORDS = np.array(["struggles", "thrives"])  # the word of each code


def scaled_knn(k):
    return Pipeline([("scaler", StandardScaler()),
                     ("knn", KNeighborsClassifier(n_neighbors=int(k)))])


def evaluate(columns, k):
    model = scaled_knn(k).fit(X_tr[columns], y_tr)
    return float(f1_score(y_val, model.predict(X_val[columns]), average="macro"))


def sweep(columns):
    scores = [evaluate(columns, k) for k in sweep_ks]
    best = int(np.argmax(scores))          # the first maximum: the smallest k
    return int(sweep_ks[best]), scores[best]


rows = []
selected_features, selected_k = list(FEATURES), 5
final_val_f1 = evaluate(selected_features, selected_k)
rows.append(("baseline", "scaled 5-NN, all 12 features", final_val_f1, True))
stage_trace.append("baseline")

new_k, score = sweep(selected_features)
rows.append(("iter-1", "k sweep [5, 7, 9, 11, 15]", score, new_k != selected_k))
selected_k, final_val_f1 = new_k, score
stage_trace.append("iter-1")

score = evaluate(SIGNAL, selected_k)
rows.append(("iter-2", "try SIGNAL features", score, score > final_val_f1))
if score > final_val_f1:
    selected_features, final_val_f1 = list(SIGNAL), score
stage_trace.append("iter-2")

new_k, score = sweep(selected_features)
rows.append(("iter-3", "repeat k sweep [5, 7, 9, 11, 15]", score, new_k != selected_k))
selected_k, final_val_f1 = new_k, score
stage_trace.append("iter-3")

log_df = pd.DataFrame(rows, columns=["step", "change", "val_f1", "accepted"])

# row 4: one F1 for each class, in the order of WORDS
guess = scaled_knn(selected_k).fit(X_tr[selected_features], y_tr).predict(X_val[selected_features])
print(dict(zip(WORDS, f1_score(y_val, guess, average=None))), final_val_f1)

final_model = scaled_knn(selected_k).fit(X[selected_features], y_code)

def predict_labels(X_test):
    return pd.Series(WORDS[final_model.predict(X_test[selected_features])], index=X_test.index)

stage_trace.append("refit")
probe = X.iloc[150:190]
probe_predictions = predict_labels(probe)
direct_probe_input = probe[list(selected_features)]
# hasattr: does the object have that attribute
if not hasattr(final_model, "feature_names_in_"):
    direct_probe_input = direct_probe_input.to_numpy()
direct_probe_codes = final_model.predict(direct_probe_input)
contract_checks = {
    "series": isinstance(probe_predictions, pd.Series),
    "length": len(probe_predictions) == len(probe),
    "index": probe_predictions.index.equals(probe.index),
    "vocab": set(probe_predictions.unique()) <= set(np.unique(y)),
}
assert all(contract_checks.values())
assert np.array_equal(probe_predictions.to_numpy() == "thrives", direct_probe_codes == 1)
assert isinstance(final_model, Pipeline) and len(final_model.steps) == 2
final_scaler = final_model.steps[0][1]
final_knn = final_model.steps[1][1]
assert isinstance(final_scaler, StandardScaler)
assert isinstance(final_knn, KNeighborsClassifier)
assert final_knn.n_neighbors == int(selected_k)
assert final_model.n_features_in_ == len(selected_features)
assert final_scaler.n_features_in_ == len(selected_features)
assert final_knn.n_features_in_ == len(selected_features)
assert int(final_scaler.n_samples_seen_) == len(X)
assert final_knn._fit_X.shape == (len(X), len(selected_features))
contract_ok = all(contract_checks.values())

def run_submission():
    table, labels = df[FEATURES], (df["outcome"] == "thrives").astype(int).to_numpy()
    fit_rows, val_rows, fit_labels, val_labels = train_test_split(
        table, labels, test_size=150, random_state=SEED, stratify=labels)

    def score_of(columns, k):
        guess = scaled_knn(k).fit(fit_rows[columns], fit_labels).predict(val_rows[columns])
        return float(f1_score(val_labels, guess, average="macro"))

    log = [["baseline", "scaled 5-NN, all 12 features", score_of(FEATURES, 5), True]]
    scores = [score_of(FEATURES, k) for k in sweep_ks]
    k_now, now = int(sweep_ks[np.argmax(scores)]), max(scores)
    log.append(["iter-1", "k sweep [5, 7, 9, 11, 15]", now, k_now != 5])
    with_signal = score_of(SIGNAL, k_now)
    log.append(["iter-2", "try SIGNAL features", with_signal, with_signal > now])
    columns = SIGNAL if with_signal > now else FEATURES
    scores = [score_of(columns, k) for k in sweep_ks]
    k_last, last = int(sweep_ks[np.argmax(scores)]), max(scores)
    log.append(["iter-3", "repeat k sweep [5, 7, 9, 11, 15]", last, k_last != k_now])
    model = scaled_knn(k_last).fit(table[columns], labels)
    rows_asked = table.iloc[150:190]
    guess = pd.Series(WORDS[model.predict(rows_asked[columns])], index=rows_asked.index)
    return (pd.DataFrame(log, columns=["step", "change", "val_f1", "accepted"]), last, list(columns),
            k_last, guess)

# The asserts below apply the printed rules to your own log, recipe and two rebuilds.
# They do not repeat the sweeps: the solution confirms the scores and the selected recipe.
_steps = ["baseline", "iter-1", "iter-2", "iter-3"]
_changes = ["scaled 5-NN, all 12 features",
            "k sweep [5, 7, 9, 11, 15]",
            "try SIGNAL features",
            "repeat k sweep [5, 7, 9, 11, 15]"]
assert isinstance(log_df, pd.DataFrame)
assert list(log_df.columns) == ["step", "change", "val_f1", "accepted"]
assert log_df.index.tolist() == [0, 1, 2, 3]
assert log_df["step"].tolist() == _steps
assert log_df["change"].tolist() == _changes
# pd.api.types.is_float_dtype: is this a float dtype
assert pd.api.types.is_float_dtype(log_df["val_f1"].dtype)
# pd.api.types.is_bool_dtype: is this a bool dtype
assert pd.api.types.is_bool_dtype(log_df["accepted"].dtype)
assert ((log_df["val_f1"] > 0.0) & (log_df["val_f1"] < 1.0)).all()
# Accuracy on 150 rows is a multiple of 1/150. With this data and carve, the four macro-F1 scores are not
# all such multiples, and none is 0 or 1.
_in_rows = log_df["val_f1"].to_numpy() * 150
assert not np.allclose(_in_rows, np.round(_in_rows), atol=1e-9, rtol=0)

_baseline, _sweep, _signal, _repeat = log_df["val_f1"].tolist()
_is_baseline, _new_k, _keeps_signal, _new_k_again = log_df["accepted"].tolist()
assert _is_baseline
# The sweep includes k = 5, the smallest: it never scores below the baseline, and k = 5 wins a tie.
assert _sweep >= _baseline and _new_k == (_sweep > _baseline)
assert _keeps_signal == (_signal > _sweep)
# The repeated sweep includes the current k, so it never scores below the current recipe.
_before_repeat = max(_sweep, _signal)
assert _repeat >= _before_repeat
assert _new_k_again or _repeat == _before_repeat
# On unchanged features the repeated sweep must choose the same k again.
assert _keeps_signal or not _new_k_again

assert list(selected_features) == (SIGNAL if _keeps_signal else FEATURES)
assert int(selected_k) in sweep_ks
assert _new_k or _new_k_again or int(selected_k) == 5
assert _new_k_again or not _new_k or int(selected_k) != 5
assert isinstance(final_val_f1, float) and final_val_f1 == _repeat

run_a = run_submission()
run_b = run_submission()
for rebuilt in (run_a, run_b):
    assert isinstance(rebuilt, tuple) and len(rebuilt) == 5
    assert rebuilt[0].equals(log_df)
    assert rebuilt[1] == final_val_f1
    assert list(rebuilt[2]) == list(selected_features)
    assert int(rebuilt[3]) == int(selected_k)
    assert rebuilt[4].index.equals(probe_predictions.index) and rebuilt[4].tolist() == probe_predictions.tolist()
cell_plan = [
    ("text", "Approach, Intuition and Alternatives"),
    ("code", "setup"),
    ("code", "baseline and the three moves"),
    ("code", "final fit, predict_labels and its checks"),
    ("text", "fenced excerpt of predict_labels"),
    ("code", "log checks and two rebuilds"),
    ("text", "macro-F1 and its symbols"),
    ("code", "the two CSV files"),
    ("text", "round declaration"),
]

log_df.to_csv("p17_log.csv", index=False)
pd.DataFrame({"row_id": probe.index, "prediction": probe_predictions.to_numpy()}).to_csv(
    "p17_predictions.csv", index=False)
stage_trace.append("package")

saved_log = pd.read_csv("p17_log.csv")
saved_predictions = pd.read_csv("p17_predictions.csv")
assert list(saved_log.columns) == ["step", "change", "val_f1", "accepted"]
assert len(saved_log) == 4
assert saved_log["step"].tolist() == log_df["step"].tolist()
assert saved_log["change"].tolist() == log_df["change"].tolist()
assert np.allclose(saved_log["val_f1"], log_df["val_f1"], atol=1e-12, rtol=0)
assert saved_log["accepted"].tolist() == log_df["accepted"].tolist()
assert list(saved_predictions.columns) == ["row_id", "prediction"]
assert len(saved_predictions) == 40
assert saved_predictions["row_id"].tolist() == probe.index.tolist()
assert saved_predictions["prediction"].tolist() == probe_predictions.tolist()
assert stage_trace == ["setup", "baseline", "iter-1", "iter-2", "iter-3", "refit", "package"]
'''), ("opus", '''\
def select():
    """The carve, the baseline and the three moves. Every score is found once and kept in a table."""
    everything, labels = df[FEATURES], y_code
    parts = train_test_split(everything, labels, test_size=150, random_state=SEED, stratify=labels)
    known = {}

    def score(names, k):
        if (names, k) not in known:
            pipe = Pipeline([("scale", StandardScaler()), ("near", KNeighborsClassifier(k))])
            pipe.fit(parts[0][list(names)].to_numpy(), parts[2])
            guess = pipe.predict(parts[1][list(names)].to_numpy())
            known[names, k] = float(f1_score(parts[3], guess, average="macro"))
        return known[names, k]

    def best_of(names):
        # largest score first, then the smallest k
        return min(sweep_ks.tolist(), key=lambda k: (-score(names, k), k))

    everyone, few = tuple(FEATURES), tuple(SIGNAL)
    k1 = best_of(everyone)
    better = score(few, k1) > score(everyone, k1)
    names = few if better else everyone
    k3 = best_of(names)
    log = pd.DataFrame({
        "step": ["baseline", "iter-1", "iter-2", "iter-3"],
        "change": ["scaled 5-NN, all 12 features", "k sweep [5, 7, 9, 11, 15]",
                   "try SIGNAL features", "repeat k sweep [5, 7, 9, 11, 15]"],
        "val_f1": [score(everyone, 5), score(everyone, k1), score(few, k1), score(names, k3)],
        "accepted": [True, k1 != 5, better, k3 != k1],
    })
    return log, score(names, k3), list(names), k3


def words(codes, index):
    return pd.Series(codes, index=index).map({1: "thrives", 0: "struggles"})


log_df, final_val_f1, selected_features, selected_k = select()
stage_trace += ["baseline", "iter-1", "iter-2", "iter-3"]

final_model = Pipeline([("scale", StandardScaler()), ("near", KNeighborsClassifier(selected_k))])
final_model.fit(X[selected_features].to_numpy(), y_code)

def predict_labels(X_test):
    if len(X_test) == 0:
        return pd.Series([], index=X_test.index, dtype=object)
    return words(final_model.predict(X_test[selected_features].to_numpy()), X_test.index)

stage_trace.append("refit")
probe = X.iloc[150:190]
probe_predictions = predict_labels(probe)
direct_probe_input = probe[list(selected_features)]
# hasattr: does the object have that attribute
if not hasattr(final_model, "feature_names_in_"):
    direct_probe_input = direct_probe_input.to_numpy()
direct_probe_codes = final_model.predict(direct_probe_input)
contract_checks = {
    "series": isinstance(probe_predictions, pd.Series),
    "length": len(probe_predictions) == len(probe),
    "index": probe_predictions.index.equals(probe.index),
    "vocab": set(probe_predictions.unique()) <= set(np.unique(y)),
}
assert all(contract_checks.values())
assert np.array_equal(probe_predictions.to_numpy() == "thrives", direct_probe_codes == 1)
assert isinstance(final_model, Pipeline) and len(final_model.steps) == 2
final_scaler = final_model.steps[0][1]
final_knn = final_model.steps[1][1]
assert isinstance(final_scaler, StandardScaler)
assert isinstance(final_knn, KNeighborsClassifier)
assert final_knn.n_neighbors == int(selected_k)
assert final_model.n_features_in_ == len(selected_features)
assert final_scaler.n_features_in_ == len(selected_features)
assert final_knn.n_features_in_ == len(selected_features)
assert int(final_scaler.n_samples_seen_) == len(X)
assert final_knn._fit_X.shape == (len(X), len(selected_features))
contract_ok = all(contract_checks.values())

def run_submission():
    log, score, names, k = select()
    model = Pipeline([("scale", StandardScaler()), ("near", KNeighborsClassifier(k))])
    model.fit(df[names].to_numpy(), y_code)
    asked = df.iloc[150:190]
    return log, score, names, k, words(model.predict(asked[names].to_numpy()), asked.index)

# The asserts below apply the printed rules to your own log, recipe and two rebuilds.
# They do not repeat the sweeps: the solution confirms the scores and the selected recipe.
_steps = ["baseline", "iter-1", "iter-2", "iter-3"]
_changes = ["scaled 5-NN, all 12 features",
            "k sweep [5, 7, 9, 11, 15]",
            "try SIGNAL features",
            "repeat k sweep [5, 7, 9, 11, 15]"]
assert isinstance(log_df, pd.DataFrame)
assert list(log_df.columns) == ["step", "change", "val_f1", "accepted"]
assert log_df.index.tolist() == [0, 1, 2, 3]
assert log_df["step"].tolist() == _steps
assert log_df["change"].tolist() == _changes
# pd.api.types.is_float_dtype: is this a float dtype
assert pd.api.types.is_float_dtype(log_df["val_f1"].dtype)
# pd.api.types.is_bool_dtype: is this a bool dtype
assert pd.api.types.is_bool_dtype(log_df["accepted"].dtype)
assert ((log_df["val_f1"] > 0.0) & (log_df["val_f1"] < 1.0)).all()
# Accuracy on 150 rows is a multiple of 1/150. With this data and carve, the four macro-F1 scores are not
# all such multiples, and none is 0 or 1.
_in_rows = log_df["val_f1"].to_numpy() * 150
assert not np.allclose(_in_rows, np.round(_in_rows), atol=1e-9, rtol=0)

_baseline, _sweep, _signal, _repeat = log_df["val_f1"].tolist()
_is_baseline, _new_k, _keeps_signal, _new_k_again = log_df["accepted"].tolist()
assert _is_baseline
# The sweep includes k = 5, the smallest: it never scores below the baseline, and k = 5 wins a tie.
assert _sweep >= _baseline and _new_k == (_sweep > _baseline)
assert _keeps_signal == (_signal > _sweep)
# The repeated sweep includes the current k, so it never scores below the current recipe.
_before_repeat = max(_sweep, _signal)
assert _repeat >= _before_repeat
assert _new_k_again or _repeat == _before_repeat
# On unchanged features the repeated sweep must choose the same k again.
assert _keeps_signal or not _new_k_again

assert list(selected_features) == (SIGNAL if _keeps_signal else FEATURES)
assert int(selected_k) in sweep_ks
assert _new_k or _new_k_again or int(selected_k) == 5
assert _new_k_again or not _new_k or int(selected_k) != 5
assert isinstance(final_val_f1, float) and final_val_f1 == _repeat

run_a = run_submission()
run_b = run_submission()
for rebuilt in (run_a, run_b):
    assert isinstance(rebuilt, tuple) and len(rebuilt) == 5
    assert rebuilt[0].equals(log_df)
    assert rebuilt[1] == final_val_f1
    assert list(rebuilt[2]) == list(selected_features)
    assert int(rebuilt[3]) == int(selected_k)
    assert rebuilt[4].index.equals(probe_predictions.index) and rebuilt[4].tolist() == probe_predictions.tolist()
cell_plan = [
    ("text", "Approach, Intuition and Alternatives"),
    ("code", "setup"),
    ("code", "baseline and the three moves"),
    ("code", "final fit, predict_labels and its checks"),
    ("text", "fenced excerpt of predict_labels"),
    ("code", "log checks and two rebuilds"),
    ("text", "macro-F1 and its symbols"),
    ("code", "the two CSV files"),
    ("text", "round declaration"),
]

log_df.to_csv("p17_log.csv", index=False)
probe_predictions.rename_axis("row_id").reset_index(name="prediction").to_csv(
    "p17_predictions.csv", index=False)
stage_trace.append("package")

saved_log = pd.read_csv("p17_log.csv")
saved_predictions = pd.read_csv("p17_predictions.csv")
assert list(saved_log.columns) == ["step", "change", "val_f1", "accepted"]
assert len(saved_log) == 4
assert saved_log["step"].tolist() == log_df["step"].tolist()
assert saved_log["change"].tolist() == log_df["change"].tolist()
assert np.allclose(saved_log["val_f1"], log_df["val_f1"], atol=1e-12, rtol=0)
assert saved_log["accepted"].tolist() == log_df["accepted"].tolist()
assert list(saved_predictions.columns) == ["row_id", "prediction"]
assert len(saved_predictions) == 40
assert saved_predictions["row_id"].tolist() == probe.index.tolist()
assert saved_predictions["prediction"].tolist() == probe_predictions.tolist()
assert stage_trace == ["setup", "baseline", "iter-1", "iter-2", "iter-3", "refit", "package"]
''')],
    "C11-p18": [("opus", '''\
cell_audit = [
    {"cell_number": 1, "submitted_type": "code", "required_type": "text",
     "defect": "prose typed as comments; vague claims; formula not rendered; GPU claimed in Round 1",
     "repair": "text cell with the writeup; display math; drop RUNTIME and declare Round 1 CPU only"},
    {"cell_number": 2, "submitted_type": "text", "required_type": "text",
     "defect": "the python fence is never closed; the return value is an array of codes, not a Series of words",
     "repair": "close the fence; show the definition that returns the words with the index of X_test"},
    {"cell_number": 3, "submitted_type": "code", "required_type": "code",
     "defect": "accuracy printed as macro-F1; 26 candidates; ties go to the largest k; no refit on all rows",
     "repair": "f1_score with average macro; the grid of five; smallest k on ties; refit on 600 rows"},
    {"cell_number": 4, "submitted_type": "text", "required_type": "text",
     "defect": "the words mean another metric than the formula; no math, no parentheses; fence on one line, not closed",
     "repair": "the metric of the words in display math with its symbols; a fence of its own lines"},
    {"cell_number": 5, "submitted_type": "code", "required_type": "code",
     "defect": "function named predict_label; only one of the two codes gets its word; file name, row_id and index wrong; no checks",
     "repair": "predict_labels with a training label for each code; p18_predictions.csv with index=False; checks"},
    {"cell_number": 6, "submitted_type": "text", "required_type": "text",
     "defect": "no recipe, metric or protocol; no alternative; Round 1 GPU",
     "repair": "give recipe, carve, score, one measured alternative and a limit; Round 1 CPU only"},
]
cell_plan = [
    ("text", "Approach, Intuition and Alternatives"),
    ("code", "setup"),
    ("code", "audit of the raw search, then the bounded grid"),
    ("code", "final fit, predict_labels and its checks"),
    ("text", "fenced excerpt"),
    ("text", "the metric of cell 4 in display math, with its counts"),
    ("code", "the two CSV files"),
    ("text", "round policy"),
]

X_train, X_val, y_train, y_val = train_test_split(
    X, y_code, test_size=150, random_state=SEED, stratify=y_code)
trials = []
for k in range(1, 52, 2):
    trial = Pipeline([("scale", StandardScaler()),
                      ("knn", KNeighborsClassifier(n_neighbors=k))])
    trial.fit(X_train, y_train)
    trials.append((trial.score(X_val, y_val), k, trial))
_, raw_selected_k, raw_selected_model = max(trials)
raw_validation_input = X_val
if not hasattr(raw_selected_model, "feature_names_in_"):
    raw_validation_input = raw_validation_input.to_numpy()
claimed_score = raw_selected_model.score(raw_validation_input, y_val)
raw_selected_macro_f1 = f1_score(
    y_val, raw_selected_model.predict(raw_validation_input), average="macro")

# row 4: the counts of the raw model, true classes in the rows
raw_counts = np.zeros((2, 2), dtype=int)
np.add.at(raw_counts, (y_val, raw_selected_model.predict(raw_validation_input)), 1)
print(raw_counts)

scores = []
for k in K_GRID:
    candidate = Pipeline([("scale", StandardScaler()),
                          ("knn", KNeighborsClassifier(n_neighbors=int(k)))]).fit(X_train, y_train)
    scores.append(f1_score(y_val, candidate.predict(X_val), average="macro"))
winner = int(np.argmax(scores))
selection_log = pd.DataFrame({"k": K_GRID, "val_f1": scores, "selected": np.arange(5) == winner})
selected_k = int(K_GRID[winner])
corrected_val_f1 = float(scores[winner])
stage_trace.append("select")

final_model = Pipeline([("scale", StandardScaler()),
                        ("knn", KNeighborsClassifier(n_neighbors=selected_k))]).fit(X, y_code)

def predict_labels(X_test):
    return pd.Series(np.array(["struggles", "thrives"])[final_model.predict(X_test)], index=X_test.index)

stage_trace.append("refit")
probe = X.iloc[50:90]
probe_predictions = predict_labels(probe)
direct_probe_input = probe
if not hasattr(final_model, "feature_names_in_"):
    direct_probe_input = direct_probe_input.to_numpy()
direct_probe_codes = final_model.predict(direct_probe_input)
contract_checks = {
    "series": isinstance(probe_predictions, pd.Series),
    "length": len(probe_predictions) == len(probe),
    "index": probe_predictions.index.equals(probe.index),
    "vocab": set(probe_predictions.unique()) <= set(np.unique(y)),
}
assert all(contract_checks.values())
assert np.array_equal(probe_predictions.to_numpy() == "thrives", direct_probe_codes == 1)
contract_ok = all(contract_checks.values())

pd.DataFrame(cell_audit).to_csv("p18_audit.csv", index=False)
pd.DataFrame({"row_id": probe.index, "prediction": probe_predictions.to_numpy()}).to_csv(
    "p18_predictions.csv", index=False)
stage_trace.append("package")

# The asserts below check your carve, models, log and files against the printed protocol and each other.
# They do not repeat either search: the solution confirms the raw winner and the grid scores.
_carve = train_test_split(X, y_code, test_size=150, random_state=SEED, stratify=y_code)
for _yours, _pinned in zip((X_train, X_val, y_train, y_val), _carve):
    assert np.array_equal(np.asarray(_yours), np.asarray(_pinned))

def _parts(model, rows, neighbors):
    """Check one scaled-kNN pipeline: its two steps, its k, and how many rows it was fitted on."""
    assert isinstance(model, Pipeline) and len(model.steps) == 2
    scaler, knn = model.steps[0][1], model.steps[1][1]
    assert isinstance(scaler, StandardScaler) and isinstance(knn, KNeighborsClassifier)
    assert knn.n_neighbors == neighbors
    assert model.n_features_in_ == scaler.n_features_in_ == knn.n_features_in_ == len(FEATURES)
    assert int(scaler.n_samples_seen_) == rows and knn._fit_X.shape == (rows, len(FEATURES))

# The raw draft tries odd k from 1 to 51 and fits on the training carve only.
assert int(raw_selected_k) in range(1, 52, 2)
_parts(raw_selected_model, len(X_train), int(raw_selected_k))
_raw_input = X_val if hasattr(raw_selected_model, "feature_names_in_") else X_val.to_numpy()
assert claimed_score == raw_selected_model.score(_raw_input, y_val)
assert raw_selected_macro_f1 == f1_score(y_val, raw_selected_model.predict(_raw_input), average="macro")

assert isinstance(selection_log, pd.DataFrame)
assert list(selection_log.columns) == ["k", "val_f1", "selected"]
assert selection_log.index.tolist() == [0, 1, 2, 3, 4]
assert selection_log["k"].tolist() == K_GRID.tolist()
assert pd.api.types.is_float_dtype(selection_log["val_f1"].dtype)
assert pd.api.types.is_bool_dtype(selection_log["selected"].dtype)
assert int(selection_log["selected"].sum()) == 1
_logged = selection_log["val_f1"].to_numpy()
assert ((0.0 < _logged) & (_logged < 1.0)).all()
# Accuracy on 150 rows is a multiple of 1/150. With this data and carve, the five macro-F1 scores are not
# all such multiples, and none is 0 or 1.
assert not np.allclose(_logged * 150, np.round(_logged * 150), atol=1e-9, rtol=0)
# The grid is increasing, so the smallest k on a tie has no equal score above it in the log.
_position = int(np.argmax(selection_log["selected"]))
assert (_logged[:_position] < _logged[_position]).all()
assert (_logged[_position:] <= _logged[_position]).all()
assert int(selected_k) == selection_log["k"].iloc[_position]
assert isinstance(corrected_val_f1, float) and corrected_val_f1 == _logged[_position]
# The same k, carve and metric must give the same score in both parts.
for _k, _score in zip(K_GRID, _logged):
    assert _k != int(raw_selected_k) or np.isclose(_score, raw_selected_macro_f1, atol=1e-12, rtol=0)
_parts(final_model, len(X), int(selected_k))
assert np.array_equal(probe_predictions.to_numpy() == "thrives", direct_probe_codes == 1)

saved_audit = pd.read_csv("p18_audit.csv")
saved_predictions = pd.read_csv("p18_predictions.csv")
assert list(saved_audit.columns) == ["cell_number", "submitted_type", "required_type", "defect", "repair"]
assert saved_audit["cell_number"].tolist() == [1, 2, 3, 4, 5, 6]
assert saved_audit["submitted_type"].tolist() == ["code", "text", "code", "text", "code", "text"]
assert set(saved_audit["required_type"]) <= {"text", "code", "split"}
# .str.strip(): trim each string; .ne(""): True where not empty
assert saved_audit["defect"].str.strip().ne("").all()
assert saved_audit["repair"].str.strip().ne("").all()
assert list(saved_predictions.columns) == ["row_id", "prediction"]
assert len(saved_predictions) == 40
assert saved_predictions["row_id"].tolist() == probe.index.tolist()
assert saved_predictions["prediction"].tolist() == probe_predictions.tolist()
assert stage_trace == ["setup", "select", "refit", "package"]
'''), ("opus", '''\
cell_audit = pd.DataFrame(
    [(1, "code", "split", "comments instead of prose; unrendered formula; RUNTIME claims a GPU",
      "move the prose and the formula to text; keep only CPU setup in code"),
     (2, "text", "text", "fence not closed; no Series; codes, not words", "matched fences around the repaired function"),
     (3, "code", "code", "accuracy called macro-F1; unbounded list of k; max takes the larger k; no full fit",
      "true macro-F1; K_GRID; smallest k; fit on all 600 rows"),
     (4, "text", "text", "words and formula name two metrics; no parentheses; one-line fence without an end",
      "display math for the metric of the words, with its counts; a proper block"),
     (5, "code", "code", "wrong function name; code 0 stays a number, written as text; wrong file and columns",
      "predict_labels with a word for both codes; the named file with row_id and prediction"),
     (6, "text", "text", "no numbers, no alternative, illegal GPU statement",
      "numbers from the log, one alternative, one limitation, CPU only in Round 1")],
    columns=["cell_number", "submitted_type", "required_type", "defect", "repair"])
cell_plan = [("text", "writeup"), ("code", "setup and selection"), ("code", "final model and function"),
             ("text", "fence"), ("text", "formula"), ("code", "files"), ("text", "round policy")]

X_train, X_val, y_train, y_val = train_test_split(
    X, y_code, test_size=150, random_state=SEED, stratify=y_code)


def fit_knn(k, rows, labels):
    return Pipeline([("scale", StandardScaler()), ("knn", KNeighborsClassifier(k))]).fit(
        rows.to_numpy(), labels)


# max over (score, k, model) gives equal scores to the larger k
models = {k: fit_knn(k, X_train, y_train) for k in range(1, 52, 2)}
raw_selected_k = None
top = -1.0
for k, model in models.items():
    right = model.score(X_val.to_numpy(), y_val)
    if right >= top:
        raw_selected_k, top = k, right
raw_selected_model = models[raw_selected_k]
raw_validation_input = X_val
if not hasattr(raw_selected_model, "feature_names_in_"):
    raw_validation_input = raw_validation_input.to_numpy()
claimed_score = raw_selected_model.score(raw_validation_input, y_val)
raw_selected_macro_f1 = f1_score(
    y_val, raw_selected_model.predict(raw_validation_input), average="macro")

selection_log = pd.DataFrame({"k": K_GRID})
selection_log["val_f1"] = [
    f1_score(y_val, models[k].predict(X_val.to_numpy()), average="macro") for k in K_GRID.tolist()]
best = selection_log.sort_values(["val_f1", "k"], ascending=[False, True]).iloc[0]
selected_k = int(best["k"])
selection_log["selected"] = selection_log["k"] == selected_k
corrected_val_f1 = float(best["val_f1"])
stage_trace.append("select")

final_model = fit_knn(selected_k, X, y_code)

def predict_labels(X_test):
    if len(X_test) == 0:
        return pd.Series([], index=X_test.index, dtype=object)
    return pd.Series(["thrives" if code else "struggles" for code in final_model.predict(X_test.to_numpy())],
                     index=X_test.index)

stage_trace.append("refit")
probe = X.iloc[50:90]
probe_predictions = predict_labels(probe)
direct_probe_input = probe
if not hasattr(final_model, "feature_names_in_"):
    direct_probe_input = direct_probe_input.to_numpy()
direct_probe_codes = final_model.predict(direct_probe_input)
contract_checks = {
    "series": isinstance(probe_predictions, pd.Series),
    "length": len(probe_predictions) == len(probe),
    "index": probe_predictions.index.equals(probe.index),
    "vocab": set(probe_predictions.unique()) <= set(np.unique(y)),
}
assert all(contract_checks.values())
assert np.array_equal(probe_predictions.to_numpy() == "thrives", direct_probe_codes == 1)
contract_ok = all(contract_checks.values())

cell_audit.to_csv("p18_audit.csv", index=False)
probe_predictions.rename_axis("row_id").reset_index(name="prediction").to_csv(
    "p18_predictions.csv", index=False)
stage_trace.append("package")

# The asserts below check your carve, models, log and files against the printed protocol and each other.
# They do not repeat either search: the solution confirms the raw winner and the grid scores.
_carve = train_test_split(X, y_code, test_size=150, random_state=SEED, stratify=y_code)
for _yours, _pinned in zip((X_train, X_val, y_train, y_val), _carve):
    assert np.array_equal(np.asarray(_yours), np.asarray(_pinned))

def _parts(model, rows, neighbors):
    """Check one scaled-kNN pipeline: its two steps, its k, and how many rows it was fitted on."""
    assert isinstance(model, Pipeline) and len(model.steps) == 2
    scaler, knn = model.steps[0][1], model.steps[1][1]
    assert isinstance(scaler, StandardScaler) and isinstance(knn, KNeighborsClassifier)
    assert knn.n_neighbors == neighbors
    assert model.n_features_in_ == scaler.n_features_in_ == knn.n_features_in_ == len(FEATURES)
    assert int(scaler.n_samples_seen_) == rows and knn._fit_X.shape == (rows, len(FEATURES))

# The raw draft tries odd k from 1 to 51 and fits on the training carve only.
assert int(raw_selected_k) in range(1, 52, 2)
_parts(raw_selected_model, len(X_train), int(raw_selected_k))
_raw_input = X_val if hasattr(raw_selected_model, "feature_names_in_") else X_val.to_numpy()
assert claimed_score == raw_selected_model.score(_raw_input, y_val)
assert raw_selected_macro_f1 == f1_score(y_val, raw_selected_model.predict(_raw_input), average="macro")

assert isinstance(selection_log, pd.DataFrame)
assert list(selection_log.columns) == ["k", "val_f1", "selected"]
assert selection_log.index.tolist() == [0, 1, 2, 3, 4]
assert selection_log["k"].tolist() == K_GRID.tolist()
assert pd.api.types.is_float_dtype(selection_log["val_f1"].dtype)
assert pd.api.types.is_bool_dtype(selection_log["selected"].dtype)
assert int(selection_log["selected"].sum()) == 1
_logged = selection_log["val_f1"].to_numpy()
assert ((0.0 < _logged) & (_logged < 1.0)).all()
# Accuracy on 150 rows is a multiple of 1/150. With this data and carve, the five macro-F1 scores are not
# all such multiples, and none is 0 or 1.
assert not np.allclose(_logged * 150, np.round(_logged * 150), atol=1e-9, rtol=0)
# The grid is increasing, so the smallest k on a tie has no equal score above it in the log.
_position = int(np.argmax(selection_log["selected"]))
assert (_logged[:_position] < _logged[_position]).all()
assert (_logged[_position:] <= _logged[_position]).all()
assert int(selected_k) == selection_log["k"].iloc[_position]
assert isinstance(corrected_val_f1, float) and corrected_val_f1 == _logged[_position]
# The same k, carve and metric must give the same score in both parts.
for _k, _score in zip(K_GRID, _logged):
    assert _k != int(raw_selected_k) or np.isclose(_score, raw_selected_macro_f1, atol=1e-12, rtol=0)
_parts(final_model, len(X), int(selected_k))
assert np.array_equal(probe_predictions.to_numpy() == "thrives", direct_probe_codes == 1)

saved_audit = pd.read_csv("p18_audit.csv")
saved_predictions = pd.read_csv("p18_predictions.csv")
assert list(saved_audit.columns) == ["cell_number", "submitted_type", "required_type", "defect", "repair"]
assert saved_audit["cell_number"].tolist() == [1, 2, 3, 4, 5, 6]
assert saved_audit["submitted_type"].tolist() == ["code", "text", "code", "text", "code", "text"]
assert set(saved_audit["required_type"]) <= {"text", "code", "split"}
# .str.strip(): trim each string; .ne(""): True where not empty
assert saved_audit["defect"].str.strip().ne("").all()
assert saved_audit["repair"].str.strip().ne("").all()
assert list(saved_predictions.columns) == ["row_id", "prediction"]
assert len(saved_predictions) == 40
assert saved_predictions["row_id"].tolist() == probe.index.tolist()
assert saved_predictions["prediction"].tolist() == probe_predictions.tolist()
assert stage_trace == ["setup", "select", "refit", "package"]
''')],
    "C11-p19": [("opus", '''\
# 187 = 11 * 17 and 323 = 19 * 17
p = -11
q = 19
decoded = q - p
'''), ("opus", '''\
p, q = -187, 323
p, q = p // 17, q // 17                    # the common factor, found by hand
decoded = q + abs(p)
''')],
    "C11-p20": [("opus", '''\
# 299 = 13 * 23 and 391 = 17 * 23; then both signs turn
a = 13
b = -17
decoded = 100 * a + b
'''), ("opus", '''\
a, b = -299 // -23, 391 // -23
decoded = 100 * a + b
# Dividing by the gcd alone leaves the first coordinate negative, which rule 3 forbids.
''')],
    "C11-p24": [("opus", '''\
def competition_ranks(values):
    larger = values[None, :] > values[:, None]     # row i: which entries beat entry i
    return 1 + larger.sum(axis=1)


ranks = competition_ranks(values)
tie_ok = bool(ranks[0] == ranks[3] and ranks[2] == ranks[5])
'''), ("opus", '''\
def competition_ranks(values):
    n = values.shape[0]
    not_better = values >= values[:, np.newaxis]   # column i: which entries are at most entry i
    return n + 1 - np.sum(not_better, axis=0)


ranks = competition_ranks(values)
equal = values[:, np.newaxis] == values
tie_ok = bool(np.all((ranks[:, np.newaxis] == ranks)[equal]))
''')],
    # The unit's in-class Try-its (plan aio-013), solved from the lesson's text alone.
    "c11-try-prediction-contract": [("opus", '''\
def predict_labels(X_test):
    tall = X_test["height_cm"] > 20
    leafy = X_test["leaves"] >= 8
    code = np.where(X_test["indoors"] == 1, tall, leafy)
    return pd.Series(np.where(code, "repot", "keep"), index=X_test.index)
'''), ("opus", '''\
def predict_labels(X_test):
    # row by row, in the order of the table
    answers = []
    for inside, height, leaves in zip(X_test["indoors"], X_test["height_cm"], X_test["leaves"]):
        code = int(height > 20) if inside == 1 else int(leaves >= 8)
        answers.append(["keep", "repot"][code])
    return pd.Series(answers, index=X_test.index, name="label")
''')],
    "c11-try-api-constraints": [("opus", '''\
def first_alarm(table, limits):
    above = table > limits[:, None]
    return np.where(above.any(axis=1), above.argmax(axis=1), -1)
'''), ("opus", '''\
def first_alarm(table, limits):
    # columns before the first alarm: those where no level has been above the limit so far
    quiet = (np.cumsum(table > limits.reshape(-1, 1), axis=1) == 0).sum(axis=1)
    return np.where(quiet == table.shape[1], -1, quiet)
''')],
    "c11-try-metric-iteration": [("opus", '''\
def accepted_changes(log):
    current = log[0]
    names = []
    for trial in log[1:]:
        fair = trial["carve"] == current["carve"] and trial["metric"] == current["metric"]
        if fair and trial["score"] > current["score"]:
            current = trial
            names.append(trial["change"])
    return names
'''), ("opus", '''\
def accepted_changes(log):
    # the current score is the best of all comparable scores so far
    fair = [t for t in log if (t["carve"], t["metric"]) == (log[0]["carve"], log[0]["metric"])]
    return [t["change"] for i, t in enumerate(fair) if i > 0 and t["score"] > max(u["score"] for u in fair[:i])]
''')],
}
