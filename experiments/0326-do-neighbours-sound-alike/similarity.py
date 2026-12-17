"""Are pairs at one distance more alike than pairs at another?"""

from collections import defaultdict

import numpy as np
from catalogue import kilometres
from scipy.sparse import csr_matrix

BINS = {
    "0-1": (0, 1),
    "1-5": (1, 5),
    "5-25": (5, 25),
    "25-200": (25, 200),
    "200-500": (200, 500),
    "500-1000": (500, 1000),
    "1000-2000": (1000, 2000),
    "2000+": (2000, 20000),
}


class Contrast:
    """Near partners against far partners for the same anchors.

    Every anchor person counts once and every partner person once within an
    anchor. Each near partner has stand-ins farther away, recorded in the same
    archive, quarter and file format as the partner.
    """

    REPLACEMENTS = 20
    MAX_PARTNERS = 20

    def __init__(self, nodes, near, far, archives=None, keep=None, seed=0):
        self.archives = archives
        self.nodes = nodes
        self.rng = np.random.default_rng(seed)
        keep = np.ones(len(nodes), bool) if keep is None else keep
        partners = self._partners(near, keep)
        eligible = np.zeros(len(nodes), bool)
        for _, a, b in partners:
            eligible[[a, b]] = True
        self._weigh(partners, far, eligible)

    def _distance(self, a, others):
        n = self.nodes
        return kilometres(n.lat[a], n.lng[a], n.lat[others], n.lng[others])

    def _partners(self, near, keep):
        n, out = self.nodes, []
        self.keep = keep
        for a in np.flatnonzero(keep):
            turns = np.abs(n.quarter - n.quarter[a])
            pool = np.flatnonzero(keep & (np.minimum(turns, 4 - turns) <= 1))
            pool = pool[(n.person[pool] != n.person[a]) & self._allowed(a, pool)]
            away = self._distance(a, pool)
            close = pool[(away >= near[0]) & (away < near[1])]
            if len(close) > self.MAX_PARTNERS and near[1] > 5:
                close = self.rng.choice(close, self.MAX_PARTNERS, replace=False)
            out += [(n.person[a], a, b) for b in close if not n.together(a, b)]
        return out

    def _allowed(self, a, pool):
        if self.archives is None:
            return np.ones(len(pool), bool)
        mine, theirs = self.nodes.archive[a], self.nodes.archive[pool]
        wanted = {tuple(sorted(p)) for p in self.archives}
        return np.array([tuple(sorted((mine, t))) in wanted for t in theirs], bool)

    def _weigh(self, partners, far, eligible):
        n = self.nodes
        tree = defaultdict(lambda: defaultdict(list))
        for person, a, b in partners:
            tree[person][n.person[b]].append((a, b))
        self.anchors, left, right, weight = [], [], [], []
        owner, side = [], []
        for person, others in tree.items():
            rows = []
            for other, pairs in others.items():
                found = [
                    (a, b, c) for a, b in pairs if len(c := self._stand_ins(a, b, far, eligible))
                ]
                if found:
                    rows.append(found)
            if not rows:
                continue
            k = len(self.anchors)
            self.anchors.append(person)
            for found in rows:
                w = 1 / len(rows) / len(found)
                for a, b, c in found:
                    left += [a] * (1 + len(c))
                    right += [b, *c]
                    weight += [w] + [w / len(c)] * len(c)
                    side += [1] + [-1] * len(c)
                    owner += [k] * (1 + len(c))
        self.left, self.right = np.array(left, int), np.array(right, int)
        self.weight = np.array(weight, float)
        self.side, self.owner = np.array(side, int), np.array(owner, int)
        self.person_pairs = len(
            {tuple(sorted((p, o))) for p, others in tree.items() for o in others}
        )
        share = self.weight * self.side / max(1, len(self.anchors))
        self.matrix = csr_matrix((share, (self.left, self.right)), (len(n), len(n)))
        home = {p: b for p, b in zip(n.person, n.block)}
        self.block = np.array([home[p] for p in self.anchors])
        self.wide_block = np.array([self._widen(b) for b in self.block])

    @staticmethod
    def _widen(block, factor=3):
        row, column = map(int, block.split(":"))
        return f"{row // factor}:{column // factor}"

    def _stand_ins(self, a, b, far, eligible):
        n = self.nodes
        pool = np.flatnonzero(
            (n.archive == n.archive[b])
            & (n.quarter == n.quarter[b])
            & (n.format == n.format[b])
            & eligible
        )
        away = self._distance(a, pool)
        pool = pool[(away >= far[0]) & (away < far[1]) & (n.person[pool] != n.person[a])]
        if not len(pool):
            return []
        return list(self.rng.choice(pool, self.REPLACEMENTS))

    def per_anchor(self, values, order=None, side=None):
        """Near minus far likeness for each anchor, one column per measure."""
        z = values if order is None else values[order]
        out = np.zeros((len(self.anchors), z.shape[1]))
        use = slice(None) if side is None else self.side == side
        sign = self.side[use] if side is None else 1
        w = (self.weight[use] * sign)[:, None]
        np.add.at(out, self.owner[use], w * z[self.left[use]] * z[self.right[use]])
        return out

    def fast_mean(self, values, order):
        z = values[order]
        return float(np.sum(z * (self.matrix @ z))) / z.shape[1]


class Judge:
    """Intervals over map blocks, p values from shuffling people among places."""

    DRAWS = 5000
    SHUFFLES = 2000

    def __init__(self, contrast, wide=False, seed=1):
        self.contrast = contrast
        self.rng = np.random.default_rng(seed)
        blocks = contrast.wide_block if wide else contrast.block
        _, codes = np.unique(blocks, return_inverse=True)
        self.codes, self.blocks = codes, codes.max() + 1 if len(codes) else 0
        draws = self.rng.integers(0, self.blocks, (self.DRAWS, self.blocks))
        self.times = np.stack([np.bincount(d, minlength=self.blocks) for d in draws])

    def interval(self, per_anchor):
        total = np.bincount(self.codes, per_anchor, self.blocks)
        size = np.bincount(self.codes, minlength=self.blocks)
        means = (self.times @ total) / np.maximum(self.times @ size, 1)
        low, high = np.percentile(means, [2.5, 97.5])
        p = 2 * min(np.mean(means <= 0), np.mean(means >= 0))
        return {
            "estimate": round(float(per_anchor.mean()), 4),
            "low": round(float(low), 4),
            "high": round(float(high), 4),
            "bootstrap_p": round(float(min(1, max(p, 1 / self.DRAWS))), 4),
        }

    def orders(self):
        n = self.contrast.nodes
        people = defaultdict(list)
        for i, person in enumerate(n.person):
            people[person].append(i)
        strata = defaultdict(list)
        for mine in people.values():
            mine = sorted(mine, key=lambda i: (n.archive[i], n.format[i]))
            strata[tuple((n.archive[i], n.format[i]) for i in mine)].append(mine)
        groups = [np.array(g) for g in strata.values()]
        while True:
            order = np.arange(len(n))
            for g in groups:
                order[g] = g[self.rng.permutation(len(g))]
            yield order

    def shuffled_p(self, values):
        real = self.contrast.fast_mean(values, np.arange(len(values)))
        orders = self.orders()
        null = np.array(
            [self.contrast.fast_mean(values, next(orders)) for _ in range(self.SHUFFLES)]
        )
        return {
            "shuffled_p": round(float((1 + np.sum(null >= real)) / (1 + len(null))), 5),
            "null_mean": round(float(null.mean()), 4),
            "null_sd": round(float(null.std()), 4),
        }

    def verdict(self, values):
        per = self.contrast.per_anchor(values).mean(1)
        return {
            "anchors": len(per),
            "blocks": int(self.blocks),
            "person_pairs": self.contrast.person_pairs,
            **self.interval(per),
            **self.shuffled_p(values),
        }
