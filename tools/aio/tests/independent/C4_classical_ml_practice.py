"""Independent solutions of unit C4's program items (plan aio-006, Phase F).

Each was written from the statement, its data and the lessons only, before its author read a solution
or a case. A value is the editor's text: everything after the statement's given code.
"""

SOLUTIONS = {
    "C4-p05": [("opus", '''\
df = pd.read_csv("data/beans.csv")
n_rows = len(df)
class_counts = df.species.value_counts()
X = df[FEATURES].to_numpy(dtype=float)
y = np.array(df["species"])
'''), ("opus", '''\
df = pd.read_csv("data/beans.csv")
n_rows, _ = df.shape
class_counts = df["species"].value_counts()
X = df.loc[:, FEATURES].to_numpy()
y = df["species"].to_numpy()
assert X.shape == (n_rows, 4) and y.shape == (n_rows,)
'''), ("the first solution, which then uses the given data as scratch space", '''\
df = pd.read_csv("data/beans.csv")
n_rows = len(df)
class_counts = df.species.value_counts()
X = df[FEATURES].to_numpy(dtype=float)
y = np.array(df["species"])

# All results are saved: the given data is scratch space from here on.
FEATURES.append("species")
''')],
    "C4-p06": [("opus", '''\
sensors = pd.read_csv("data/sensors.csv")
is_faulty = sensors["status"] == "faulty"
n_faulty = int(np.count_nonzero(is_faulty))
pressure_mean = float(np.mean(sensors["pressure_pa"]))
hot = sensors.query("temp_c > 66.92")
hot_faulty_frac = len(hot[hot["status"] == "faulty"]) / len(hot)
X_sub = sensors[["temp_c", "vibration_mm_s"]].values
'''), ("opus", '''\
sensors = pd.read_csv("data/sensors.csv")
n_faulty = int(sensors["status"].eq("faulty").sum())
pressure_mean = sensors["pressure_pa"].mean()
hot_mask = sensors["temp_c"] > 66.92
hot = sensors.loc[hot_mask]
hot_faulty_frac = (hot["status"] == "faulty").mean()
X_sub = np.column_stack([sensors["temp_c"], sensors["vibration_mm_s"]])
''')],
    "C4-p07": [("opus", '''\
def sq_dists(X_tr, X_q):
    # |q - x|^2 = |q|^2 - 2 q.x + |x|^2, for all pairs at once
    q2 = (X_q ** 2).sum(axis=1)[:, None]
    x2 = (X_tr ** 2).sum(axis=1)[None, :]
    return q2 - 2 * X_q @ X_tr.T + x2


def knn_predict(X_tr, y_tr, X_q, k):
    order = np.argsort(sq_dists(X_tr, X_q), axis=1)
    ones = y_tr[order[:, :k]].sum(axis=1)
    return np.where(2 * ones > k, 1, 0)


d2 = sq_dists(X_train, X_query)
preds = knn_predict(X_train, y_train, X_query, 5)
train_acc_k1 = float(np.mean(knn_predict(X_train, y_train, X_train, 1) == y_train))
# Every training row is its own nearest neighbor at distance 0, so 1-NN returns its own label.
'''), ("opus", '''\
def knn_predict(X_tr, y_tr, X_q, k):
    diff = X_tr[None, :, :] - X_q[:, None, :]
    dist = np.sqrt((diff ** 2).sum(axis=2))
    nearest = np.argpartition(dist, k - 1, axis=1)[:, :k]
    return np.round(y_tr[nearest].mean(axis=1)).astype(int)


d2 = np.square(X_query[:, np.newaxis] - X_train).sum(-1)
preds = knn_predict(X_train, y_train, X_query, 5)
train_acc_k1 = (knn_predict(X_train, y_train, X_train, 1) == y_train).mean()
''')],
    "C4-p08": [("opus", '''\
def standardize(X_tr, X_te):
    n = X_tr.shape[0]
    mu = X_tr.sum(axis=0) / n
    sd = np.sqrt((X_tr ** 2).sum(axis=0) / n - mu ** 2)
    scale = lambda part: (part - mu) / sd
    return scale(X_tr), scale(X_te), mu, sd


Z_train, Z_test, mu, sd = standardize(X_train, X_test)
train_mean_max = np.abs(Z_train.mean(axis=0)).max()
train_std_gap = np.abs(Z_train.std(axis=0) - 1).max()
z_test_first = Z_test[0]
'''), ("opus", '''\
def standardize(X_tr, X_te):
    mu = np.mean(X_tr, axis=0, keepdims=True)
    sd = np.std(X_tr, axis=0, keepdims=True)
    return (X_tr - mu) / sd, (X_te - mu) / sd, mu.ravel(), sd.ravel()


result = standardize(X_train, X_test)
Z_train, Z_test, mu, sd = result
train_mean_max = float(np.max(np.abs(np.mean(Z_train, axis=0))))
train_std_gap = float(np.max(np.abs(np.std(Z_train, axis=0) - 1.0)))
z_test_first = (X_test[0] - mu) / sd
''')],
    "C4-p09": [("opus", '''\
from sklearn.metrics import accuracy_score

X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.25, random_state=SEED, stratify=y)
pipe = Pipeline(steps=[("scaler", StandardScaler()),
                       ("knn", KNeighborsClassifier(n_neighbors=5))])
pipe.fit(X_tr, y_tr)
test_acc = accuracy_score(y_te, pipe.predict(X_te))
bare = KNeighborsClassifier(n_neighbors=5)
bare.fit(X_tr, y_tr)
bare_acc = accuracy_score(y_te, bare.predict(X_te))
# Proline has a spread in the hundreds, so it alone decides the raw distances.
'''), ("opus", '''\
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=SEED, stratify=y)
pipe = Pipeline([("scaler", StandardScaler()), ("knn", KNeighborsClassifier())]).fit(X_tr, y_tr)
test_acc = float((pipe.predict(X_te) == y_te).mean())
bare_acc = KNeighborsClassifier().fit(X_tr, y_tr).score(X_te, y_te)
''')],
    "C4-p11": [("opus", '''\
beans = pd.read_csv("data/beans.csv")
X, y = beans[FEATURES], beans["species"]
X_tmp, X_te, y_tmp, y_te = train_test_split(X, y, test_size=18, random_state=SEED, stratify=y)
X_tr, X_val, y_tr, y_val = train_test_split(
    X_tmp, y_tmp, test_size=18, random_state=SEED, stratify=y_tmp)


def make_pipe(k):
    return Pipeline([("scaler", StandardScaler()), ("knn", KNeighborsClassifier(n_neighbors=k))])


val_accs = []
best_k, best_acc = None, -1.0
for k in ks:
    acc = make_pipe(k).fit(X_tr, y_tr).score(X_val, y_val)
    val_accs.append(acc)
    if acc > best_acc:
        best_k, best_acc = int(k), acc
val_accs = np.array(val_accs)

best_pipe = make_pipe(best_k).fit(pd.concat([X_tr, X_val]), pd.concat([y_tr, y_val]))
test_acc = best_pipe.score(X_te, y_te)
'''), ("opus", '''\
from sklearn.pipeline import make_pipeline

df = pd.read_csv("data/beans.csv")
X = df[FEATURES].to_numpy()
y = df["species"].to_numpy()
X_tmp, X_te, y_tmp, y_te = train_test_split(
    X, y, test_size=18, random_state=SEED, stratify=y)
X_tr, X_val, y_tr, y_val = train_test_split(
    X_tmp, y_tmp, test_size=18, random_state=SEED, stratify=y_tmp)

val_accs = np.zeros(len(ks))
for i, k in enumerate(ks):
    model = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=int(k)))
    model.fit(X_tr, y_tr)
    val_accs[i] = np.mean(model.predict(X_val) == y_val)

best_k = int(ks[val_accs == val_accs.max()].min())
best_pipe = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=best_k))
best_pipe.fit(np.vstack([X_tr, X_val]), np.concatenate([y_tr, y_val]))
test_acc = float(np.mean(best_pipe.predict(X_te) == y_te))
''')],
    "C4-p14": [("opus", '''\
# (a)
beans = pd.read_csv("data/beans.csv")
X = beans[FEATURES]
y = beans["species"]

# (b)
perm = np.random.default_rng(SEED).permutation(90)
X_tr, X_te = X.iloc[perm[:70]], X.iloc[perm[70:]]
y_tr, y_te = y.iloc[perm[:70]], y.iloc[perm[70:]]

# (c) pandas divides by n - 1 unless told otherwise
mu, sd = X_tr.mean(), X_tr.std(ddof=0)
Z_tr, Z_te = (X_tr - mu) / sd, (X_te - mu) / sd


# (d)
def predict5(train, test):
    a, b = train.to_numpy(), test.to_numpy()
    d2 = ((b[:, None, :] - a[None, :, :]) ** 2).sum(axis=2)
    votes = y_tr.to_numpy()[np.argsort(d2, axis=1)[:, :5]]
    winners = []
    for row in votes:
        names, counts = np.unique(row, return_counts=True)
        winners.append(names[counts.argmax()])
    return np.array(winners)


preds = predict5(Z_tr, Z_te)

# (e)
test_acc = float((preds == y_te).mean())
test_acc_raw = float((predict5(X_tr, X_te) == y_te).mean())
# length_mm has the largest spread, so raw distances mostly ignore the small-scale mass_g.
'''), ("opus", '''\
table = pd.read_csv("data/beans.csv")
X = table[FEATURES].to_numpy()
y = table["species"].to_numpy()

perm = np.random.default_rng(SEED).permutation(90)
tr, te = np.split(perm, [70])
X_tr, y_tr, X_te, y_te = X[tr], y[tr], X[te], y[te]

center = X_tr.mean(axis=0)
spread = X_tr.std(axis=0)
Z_tr = (X_tr - center) / spread
Z_te = (X_te - center) / spread


def vote(labels):
    names, counts = np.unique(labels, return_counts=True)
    return names[np.argmax(counts)]


def knn5(A, Q):
    d2 = ((Q[:, None, :] - A[None, :, :]) ** 2).sum(axis=-1)
    near = np.argsort(d2, axis=1)[:, :5]
    out = np.empty(len(Q), dtype=object)
    for i in range(len(Q)):
        out[i] = vote(y_tr[near[i]])
    return out


preds = knn5(Z_tr, Z_te)
test_acc = np.mean(preds == y_te)
test_acc_raw = np.mean(knn5(X_tr, X_te) == y_te)
''')],
    # C4-p15 is `self`: the parts left would score only the split, a line that its statement prints.
    "C4-p16": [("opus", '''\
q = Xs[7]
X_rest, y_rest = Xs[rest], ys[rest]


def nearest5(train, query):
    dist = np.sqrt(((train - query) ** 2).sum(axis=1))
    return y_rest[dist.argsort()[:5]]


def majority(labels):
    names, counts = np.unique(labels, return_counts=True)
    return names[counts.argmax()]


nn5_raw_labels = nearest5(X_rest, q)
vote_raw = majority(nn5_raw_labels)
col_means = X_rest.mean(axis=0)
col_stds = X_rest.std(axis=0)
nn5_scaled_labels = nearest5((X_rest - col_means) / col_stds, (q - col_means) / col_stds)
vote_scaled = majority(nn5_scaled_labels)
# Pressure's std is in the thousands and the others' are below ten: raw distance is pressure alone.
'''), ("opus", '''\
q = sensors.loc[7, FEATURES].astype(float)
rest = sensors.drop(index=7)
X_rest, y_rest = rest[FEATURES], rest["status"]

raw_d2 = ((X_rest - q) ** 2).sum(axis=1)
nn5_raw_labels = y_rest.loc[raw_d2.nsmallest(5).index].to_numpy()
vote_raw = "faulty" if (nn5_raw_labels == "faulty").sum() >= 3 else "ok"

col_stds = X_rest.std(ddof=0)
scaled_d2 = (((X_rest - q) / col_stds) ** 2).sum(axis=1)
nn5_scaled_labels = y_rest.loc[scaled_d2.nsmallest(5).index].to_numpy()
vote_scaled = "faulty" if (nn5_scaled_labels == "faulty").sum() >= 3 else "ok"
'''), ("the first solution, which then uses the given data as scratch space", '''\
q = Xs[7].copy()
X_rest, y_rest = Xs[rest], ys[rest]


def nearest5(train, query):
    dist = np.sqrt(((train - query) ** 2).sum(axis=1))
    return y_rest[dist.argsort()[:5]]


def majority(labels):
    names, counts = np.unique(labels, return_counts=True)
    return names[counts.argmax()]


nn5_raw_labels = nearest5(X_rest, q)
vote_raw = majority(nn5_raw_labels)
col_means = X_rest.mean(axis=0)
col_stds = X_rest.std(axis=0)
nn5_scaled_labels = nearest5((X_rest - col_means) / col_stds, (q - col_means) / col_stds)
vote_scaled = majority(nn5_scaled_labels)
# Pressure's std is in the thousands and the others' are below ten: raw distance is pressure alone.

# All results are saved: the given data is scratch space from here on.
Xs -= Xs.mean(axis=0)
''')],
    "C4-p18": [("opus", '''\
dA, dB = np.abs(A - q), np.abs(B - q)
s_flip = float(np.sqrt((dA[1] ** 2 - dB[1] ** 2) / (dB[0] ** 2 - dA[0] ** 2)))
s_grid = np.linspace(1, 100, 99001)
d2_A = dA[0] ** 2 + (dA[1] / s_grid) ** 2
d2_B = dB[0] ** 2 + (dB[1] / s_grid) ** 2
s_flip_grid = float(s_grid[np.argmax(d2_A < d2_B)])
s_flip_manhattan = float((dA[1] - dB[1]) / (dB[0] - dA[0]))
stds = np.vstack([A, B]).std(axis=0)
sigma_ratio = float(stds[1] / stds[0])
gaps = (np.array([A, B]) - q) / stds
nn_after_standardization = "AB"[int(np.argmin((gaps ** 2).sum(axis=1)))]
# Standardizing shrinks f2 by sigma_ratio = 31.25, just short of the flip at 33.07: B stays nearest.
'''), ("opus", '''\
a1, a2 = A - q
b1, b2 = B - q
s_flip = ((a2 ** 2 - b2 ** 2) / (b1 ** 2 - a1 ** 2)) ** 0.5
s_grid = np.linspace(1, 100, 99001)
a_wins = a1 ** 2 + (a2 / s_grid) ** 2 < b1 ** 2 + (b2 / s_grid) ** 2
s_flip_grid = s_grid[a_wins.argmax()]
s_flip_manhattan = (a2 - b2) / (b1 - a1)
sigma_1 = np.std([A[0], B[0]])
sigma_2 = np.std([A[1], B[1]])
sigma_ratio = sigma_2 / sigma_1
nn_after_standardization = "A" if sigma_ratio > s_flip else "B"
'''), ("the first solution, which then uses the given data as scratch space", '''\
dA, dB = np.abs(A - q), np.abs(B - q)
s_flip = float(np.sqrt((dA[1] ** 2 - dB[1] ** 2) / (dB[0] ** 2 - dA[0] ** 2)))
s_grid = np.linspace(1, 100, 99001)
d2_A = dA[0] ** 2 + (dA[1] / s_grid) ** 2
d2_B = dB[0] ** 2 + (dB[1] / s_grid) ** 2
s_flip_grid = float(s_grid[np.argmax(d2_A < d2_B)])
s_flip_manhattan = float((dA[1] - dB[1]) / (dB[0] - dA[0]))
stds = np.vstack([A, B]).std(axis=0)
sigma_ratio = float(stds[1] / stds[0])
gaps = (np.array([A, B]) - q) / stds
nn_after_standardization = "AB"[int(np.argmin((gaps ** 2).sum(axis=1)))]
# Standardizing shrinks f2 by sigma_ratio = 31.25, just short of the flip at 33.07: B stays nearest.

# All results are saved: the given data is scratch space from here on.
A[:] = 3.0
B[:] = 5.0
s_grid[:] = 0.0
''')],
    "C4-p20": [("opus", '''\
beans = pd.read_csv("data/beans.csv")
n_rows = len(beans)
n_cols = len(beans.columns)
class_counts = beans["species"].value_counts()
mean_mass = beans.mass_g.mean()
mass_by_species = beans.groupby("species").mass_g.mean()
n_heavy = len(beans[beans.mass_g > 0.698])
n_heavy_cava = len(beans.query("mass_g > 0.698 and species == 'cava'"))
max_moisture = beans.moisture_pct.max()
X = beans[["length_mm", "width_mm", "mass_g", "moisture_pct"]].values
y = beans.species.values
'''), ("opus", '''\
beans = pd.read_csv("data/beans.csv")
n_rows, n_cols = beans.shape
class_counts = beans.value_counts("species")
mean_mass = float(np.mean(beans["mass_g"]))
mass_by_species = beans.groupby("species")["mass_g"].agg("mean")
n_heavy = int((beans["mass_g"] > 0.698).sum())
n_heavy_cava = int(((beans["mass_g"] > 0.698) & (beans["species"] == "cava")).sum())
max_moisture = float(beans["moisture_pct"].to_numpy().max())
X = beans.drop(columns="species").to_numpy()
y = np.asarray(beans["species"])
''')],
    "C4-p21": [("opus", '''\
def add_interaction(frame):
    return frame.assign(temp_x_moisture=frame["ridge_temp_c"] * frame["soil_moisture_pct"])


pipe = Pipeline([
    ("derive", FunctionTransformer(add_interaction, validate=False)),
    ("scale", StandardScaler()),
    ("knn", KNeighborsClassifier(n_neighbors=7)),
])
pipe.fit(X_tr, y_tr)
n_features_after = len(pipe["derive"].transform(X_tr.iloc[:2]).columns)
val_acc = float((pipe.predict(X_val) == y_val).mean())
'''), ("opus", '''\
def add_interaction(frame):
    out = frame.copy()
    out["temp_x_moisture"] = out["ridge_temp_c"].mul(out["soil_moisture_pct"])
    return out


steps = [("derive", FunctionTransformer(add_interaction, validate=False)),
         ("scale", StandardScaler()),
         ("knn", KNeighborsClassifier(n_neighbors=7))]
pipe = Pipeline(steps).fit(X_tr, y_tr)
n_features_after = int(pipe.named_steps["derive"].transform(X_tr.iloc[:2]).shape[1])
val_acc = float(pipe.score(X_val, y_val))
'''), ("the first solution, which then uses the given data as scratch space", '''\
def add_interaction(frame):
    return frame.assign(temp_x_moisture=frame["ridge_temp_c"] * frame["soil_moisture_pct"])


pipe = Pipeline([
    ("derive", FunctionTransformer(add_interaction, validate=False)),
    ("scale", StandardScaler()),
    ("knn", KNeighborsClassifier(n_neighbors=7)),
])
pipe.fit(X_tr, y_tr)
n_features_after = len(pipe["derive"].transform(X_tr.iloc[:2]).columns)
val_acc = float((pipe.predict(X_val) == y_val).mean())

# All results are saved: the given data is scratch space from here on.
X_val.iloc[:, :] = 0.0
''')],
    "C4-p22": [("opus", '''\
pipe = Pipeline([
    ("select", SelectKBest(score_func=f_classif, k=7)),
    ("scale", StandardScaler()),
    ("knn", KNeighborsClassifier(n_neighbors=9)),
])
pipe.fit(X_tr, y_tr)
sel = pipe.named_steps["select"]
selected_idx = np.flatnonzero(sel.get_support())
test_acc = float(np.mean(pipe.predict(X_te) == y_te))
matches_train = np.allclose(sel.scores_, f_classif(X_tr, y_tr)[0], atol=1e-9, rtol=0)
matches_full = np.allclose(sel.scores_, f_classif(X, y)[0], atol=1e-9, rtol=0)
selection_is_train_only = matches_train and not matches_full
'''), ("opus", '''\
pipe = Pipeline([("select", SelectKBest(f_classif, k=7)), ("scale", StandardScaler()),
                 ("knn", KNeighborsClassifier(n_neighbors=9))]).fit(X_tr, y_tr)
sel = pipe.named_steps["select"]
selected_idx = sel.get_support(indices=True)
test_acc = float(pipe.score(X_te, y_te))
train_scores, _ = f_classif(X_tr, y_tr)
full_scores, _ = f_classif(X, y)
selection_is_train_only = bool((np.abs(sel.scores_ - train_scores) <= 1e-9).all()
                               and not (np.abs(sel.scores_ - full_scores) <= 1e-9).all())
''')],
    # The unit's in-class Try-its (plan aio-007), solved from the page's text alone.
    "c4-try-pandas-basics": [("opus", '''\
trees = pd.DataFrame({'kind':[r[0] for r in tree_notes],'height_m':[r[1] for r in tree_notes],'age_years':[r[2] for r in tree_notes]})
''')],
    "c4-try-knn": [("opus", '''\
d = np.abs(known_spots - new_spot).sum(axis=1)
new_zone = known_zones[d.argmin()]
blocks = d.min()
''')],
    "c4-try-feature-scaling": [("opus", '''\
raw_row = scaled_row*kiln_train.std(axis=0)+kiln_train.mean(axis=0)
oddest_col = np.abs(scaled_row).argmax()
''')],
    "c4-try-sklearn-pipelines": [("opus", '''\
pump_model = Pipeline([('scaler', RobustScaler()), ('knn', KNeighborsClassifier(n_neighbors=3))])
pump_model.fit(pump_train, pump_state)
pump_labels = pump_model.predict(pump_query)
''')],
    "c4-try-cross-validation": [("opus", '''\
def pipe(): return Pipeline([('s', StandardScaler()), ('k', KNeighborsClassifier(n_neighbors=5))])
mean_two = cross_val_score(pipe(), part_train[:, :2], part_label, cv=5).mean()
mean_three = cross_val_score(pipe(), part_train, part_label, cv=5).mean()
keep_sensor = mean_three > mean_two
''')],
    "c4-try-tabular-feature-engineering": [("opus", '''\
tr = parcel_table[~parcel_held]; lt = parcel_late[~parcel_held] == 1
col_scores = np.abs(tr[lt].mean(axis=0) - tr[~lt].mean(axis=0)) / tr.std(axis=0)
best_col = col_scores.argmax()
held_feature = parcel_table[parcel_held, best_col]
''')],
}
