"""Wall-clock measurements from a verified visible session."""
from collections import Counter, defaultdict
from math import ceil
from statistics import median

from autobound.core.records import require, write


class Performance:
    """Collect timestamps during audit. Export only after the final receipt passes."""

    def __init__(self):
        self.actions = defaultdict(Counter)
        self.shop = Counter(visits=0, skipped=0, empty=0, empty_s=0, total_s=0)
        self.singles = defaultdict(list)
        self.transfer_s = 0.
        self.page = None
        self.drag = None

    def track(self, events):
        for e in events:
            yield e
            self.observe(e)

    def observe(self, e):
        kind, x, now = e["kind"], e["data"], e["t"]
        if kind == "request":
            self.start = now
            self.info = x["info"]
            self.first = self.last = None
            return
        if kind == "delivery":
            if self.first is None:
                self.first = now
            self.last = now
            return
        if kind == "state":
            if "shopSkipped" in x:
                self.shop["skipped"] += 1
            return
        if kind != "accepted":
            return
        name = x["name"]
        if name == "nudge" and "unused" in x["receipt"]:
            name = "nudge_unused"
        duration = now - self.start
        self.actions[name].update(count=1, total_s=duration, before_input_s=self.first-self.start,
                                  input_s=self.last-self.first, receipt_s=now-self.last)
        if name == "shop_open":
            self.page, self.traded = self.start, False
        elif name in ("shop_buy", "shop_reroll"):
            self.traded = True
        elif name == "shop_close":
            self.shop.update(visits=1, total_s=now-self.page)
            if not self.traded:
                self.shop.update(empty=1, empty_s=now-self.page)
            self.page = None
        elif name == "absorb_drag":
            self.drag = None if x["receipt"].get("returned") else self.start
        elif name == "intake":
            elapsed = now - self.drag
            self.singles[self.info["effect"]].append(elapsed)
            self.transfer_s += elapsed
            self.drag = None
        elif name == "bulk_intake":
            # Older journals may close a drag with a group. Never count
            # that time as an individual conversion.
            self.drag = None

    def report(self):
        def sample(values):
            durations = sorted(values)
            return rounded(dict(count=len(values), total_s=sum(values), median_s=median(durations),
                                p95_s=durations[ceil(.95 * len(values)) - 1]))

        return dict(shop=rounded(self.shop), actions={k: rounded(v) for k, v in self.actions.items()},
                    transfers={key: sample(values) for key, values in sorted(self.singles.items())})

    def export(self, folder, result):
        metrics = result.get("absorption")
        if metrics:
            require(sum(map(len, self.singles.values())) == metrics["individual"]
                    and round(self.transfer_s, 3) == metrics["individual_s"],
                    "Inconsistent individual transfer timings")
        write(folder / "timing.json", self.report())


def rounded(row):
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}
