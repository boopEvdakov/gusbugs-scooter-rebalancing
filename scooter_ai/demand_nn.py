"""Neural network that learns "which zone is what and when": demand per zone and hour.

Week 13: feed-forward network, ReLU hidden layers, Softplus output, trained by
back-propagation of the error (T - O). A single-layer perceptron (no hidden layer)
is kept as a baseline: like XOR, "nightlife x Friday x 1 AM" is not linearly separable.

Inputs per (zone, day, hour):
  * POI mix of the zone (residential, transport, business, mall, park, nightlife),
    distance to center, coordinates     -> what the zone IS (map data, always known)
  * hour (sin/cos), day of week one-hot  -> WHEN
  * recent observed rate for this zone & hour + confidence flag -> what we SAW lately
    (lets the network adapt to things the map doesn't know, e.g. a new hotspot)
Target: observed trip starts. Censoring: rows where the zone had NO scooter are
dropped (zero trips there means "no supply", not "no demand").
"""
import numpy as np

from city import day_kind, effective_dow


class MLP:
    def __init__(self, sizes, seed=0):
        rng = np.random.default_rng(seed)
        self.W = [rng.normal(0, np.sqrt(2.0 / a), (a, b)) for a, b in zip(sizes[:-1], sizes[1:])]
        self.b = [np.zeros(b) for b in sizes[1:]]
        self.vW = [np.zeros_like(w) for w in self.W]
        self.vb = [np.zeros_like(b) for b in self.b]

    def forward(self, X):
        acts, pre = [X], []
        a = X
        for k, (W, b) in enumerate(zip(self.W, self.b)):
            u = a @ W + b
            pre.append(u)
            last = k == len(self.W) - 1
            a = np.logaddexp(0, u) if last else np.maximum(u, 0)   # Softplus / ReLU
            acts.append(a)
        return acts, pre

    def predict(self, X):
        return self.forward(X)[0][-1].ravel()

    def fit(self, X, y, epochs=30, lr=0.003, batch=128, momentum=0.9, l2=1e-4, seed=0):
        rng = np.random.default_rng(seed)
        y = y.reshape(-1, 1)
        for _ in range(epochs):
            idx = rng.permutation(len(X))
            for s in range(0, len(X), batch):
                bi = idx[s:s + batch]
                acts, pre = self.forward(X[bi])
                # MSE loss: dL/dO = (O - T); Softplus' = sigmoid
                delta = (acts[-1] - y[bi]) / len(bi) * (0.5 * (1 + np.tanh(0.5 * pre[-1])))
                for k in range(len(self.W) - 1, -1, -1):
                    gW = acts[k].T @ delta + l2 * self.W[k]
                    gb = delta.sum(0)
                    if k > 0:
                        delta = (delta @ self.W[k].T) * (pre[k - 1] > 0)   # ReLU'
                    self.vW[k] = momentum * self.vW[k] - lr * gW
                    self.vb[k] = momentum * self.vb[k] - lr * gb
                    self.W[k] += self.vW[k]
                    self.b[k] += self.vb[k]
        return self


class DemandModel:
    def __init__(self, city, hidden=(48, 24), window_days=28, seed=0):
        self.city = city
        Z = city.Z
        c = city.coords / city.size
        self.static = np.column_stack([city.feat, city.dist_center / 4.0, c])   # (Z, 9)
        self.rec_rate = np.zeros((Z, 24))
        self.rec_w = np.zeros((Z, 24))
        self.window = window_days
        self.data = []                     # list of (X_day, y_day)
        self.n_features = self.static.shape[1] + 4 + 7 + 2 + 2
        self.net = MLP([self.n_features, *hidden, 1], seed=seed)
        self.mu = None
        self.sd = None
        self.trained = False

    # -------------------------------------------------------------- features
    def features(self, day, hours, zones=None):
        zones = np.arange(self.city.Z) if zones is None else np.asarray(zones)
        rows = []
        for h in hours:
            dow = effective_dow(day, h)
            t = np.array([np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24),
                          np.sin(4 * np.pi * h / 24), np.cos(4 * np.pi * h / 24)])
            onehot = np.eye(7)[dow]
            kind = day_kind(day, h)
            hol = np.array([kind == "holiday", kind == "pre"], float)
            rec = np.column_stack([self.rec_rate[zones, h],
                                   (self.rec_w[zones, h] > 0.5).astype(float)])
            rows.append(np.column_stack([self.static[zones],
                                         np.tile(np.concatenate([t, onehot, hol]), (len(zones), 1)),
                                         rec]))
        return np.vstack(rows)

    # -------------------------------------------------------------- data flow
    def add_day(self, day, obs, supply, decay=0.75, freeze=None):
        """obs, supply: (24, Z) for one finished day. Rows use lag features computed
        from previous days only (no leakage), then the lag memory is updated.
        freeze: zones hit by a TEMPORARY event today - no rows, memory kept as before
        the event, so the forecast snaps back when the event is over."""
        if freeze is not None and len(freeze):
            supply = supply.copy()
            supply[:, freeze] = 0
            keep_rate, keep_w = self.rec_rate[freeze].copy(), self.rec_w[freeze].copy()
        Xs, ys = [], []
        for h in range(24):
            z = np.flatnonzero(supply[h] > 0)
            if len(z):
                Xs.append(self.features(day, [h], z))
                ys.append(obs[h, z].astype(float))
        if Xs:
            self.data.append((day, np.vstack(Xs), np.concatenate(ys)))
        self.data = [d for d in self.data if d[0] > day - self.window]
        has = supply.T > 0                                         # (Z, 24)
        w_new = self.rec_w * decay
        self.rec_rate = np.where(has, (self.rec_rate * w_new + obs.T) / (w_new + 1), self.rec_rate)
        self.rec_w = np.where(has, w_new + 1, w_new)
        if freeze is not None and len(freeze):
            self.rec_rate[freeze], self.rec_w[freeze] = keep_rate, keep_w

    def train(self, epochs=40, lr=0.003):
        X = np.vstack([d[1] for d in self.data])
        y = np.concatenate([d[2] for d in self.data])
        if self.mu is None:
            # std floor: on the first night e.g. the day-of-week one-hot is constant
            self.mu, self.sd = X.mean(0), np.maximum(X.std(0), 0.3)
        self.net.fit((X - self.mu) / self.sd, y, epochs=epochs, lr=lr,
                     seed=len(self.data))
        self.trained = True

    def last_day_error(self):
        """Mean abs error of the current net on the most recent day (before retrain)."""
        if not self.trained or not self.data:
            return None
        _, X, y = self.data[-1]
        return float(np.abs(self.net.predict((X - self.mu) / self.sd) - y).mean())

    def predict(self, day, hours):
        """Expected departures, shape (Z, len(hours))."""
        X = self.features(day, hours)
        p = self.net.predict((X - self.mu) / self.sd)
        return p.reshape(len(hours), self.city.Z).T


class LinearModel(DemandModel):
    """Single-layer perceptron baseline (no hidden layer)."""

    def __init__(self, city, **kw):
        super().__init__(city, hidden=(), **kw)
