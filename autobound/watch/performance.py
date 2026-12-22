"""Wall-clock measurements from a verified visible session."""
from collections import Counter, defaultdict
from statistics import median

from autobound.core.records import require, write, write_csv


class Performance:
    """Collect timestamps during audit. Export only after the final receipt passes."""

    def __init__(self):
        self.actions = defaultdict(Counter)
        self.shop = Counter(visits=0, skipped=0, empty=0, empty_s=0, total_s=0)
        self.singles = defaultdict(list)
        self.groups = []
        self.locks = {}
        self.lock_time = 0.0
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
            self.first = self.last = self.removal = None
            return
        if kind == "delivery":
            if self.first is None:
                self.first = now
            self.last = now
            return
        if kind == "state":
            if "absorbed" in x:
                self.removal = now
            if "shopSkipped" in x:
                self.shop["skipped"] += 1
            return
        if kind != "accepted":
            return
        name, r = x["name"], x["receipt"]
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
        elif name == "absorb_lock":
            self.lock_time += duration
            if not r.get("skipped"):
                if r["locked"]:
                    self.locks[r["id"]] = [duration, None]
                else:
                    # An inherited lock has no setup cost in this segment.
                    _, origin = self.locks.pop(r["id"], (0, None))
                    if origin is not None:
                        origin["unlock_s"] += duration
                        origin["unlocks"] += 1
        elif name == "absorb_drag":
            self.drag = self.start
        elif name == "intake":
            if self.info["effect"] == "convert" and len(r["marks"]) == 5:
                self.singles[r["id"]].append(now-self.drag)
            self.drag = None
        elif name == "bulk_intake":
            row = dict(wave=e["wave"], action=x["action"], receiver=r["id"], donors=r["taken"],
                       press_to_last_s=self.removal-self.last, press_to_receipt_s=now-self.last,
                       hold_s=now-self.drag, locks=0, lock_s=0., unlocks=0, unlock_s=0.)
            # Charge a lock once, to the first confirmed group it protects.
            for unit in self.info["locked"]:
                lock = self.locks.get(unit)
                if lock and lock[1] is None:
                    lock[1] = row
                    row["locks"] += 1
                    row["lock_s"] += lock[0]
            self.groups.append(row)
            self.drag = None

    def rows(self):
        medians = {unit: median(samples) for unit, samples in self.singles.items() if len(samples) >= 3}
        for g in self.groups:
            unit = g["receiver"]
            reference = medians.get(unit)
            actual = g["hold_s"] + g["lock_s"] + g["unlock_s"]
            baseline = reference * g["donors"] if reference is not None else None
            yield dict(g, total_s=actual, single_samples=len(self.singles[unit]),
                       single_median_s=reference, estimated_individual_s=baseline,
                       estimated_saved_s=None if baseline is None else baseline-actual)

    @staticmethod
    def by_size(rows):
        groups = defaultdict(list)
        for r in rows:
            groups[r["donors"]].append(r)
        for n, subset in sorted(groups.items()):
            count = len(subset)
            comparable = [r["estimated_saved_s"] for r in subset if r["estimated_saved_s"] is not None]
            yield dict(donors=n, groups=count, mean_hold_s=sum(r["hold_s"] for r in subset)/count,
                       mean_press_to_last_s=sum(r["press_to_last_s"] for r in subset)/count,
                       mean_with_locks_s=sum(r["total_s"] for r in subset)/count,
                       comparable=len(comparable), estimated_saved_s=sum(comparable) if comparable else None)

    def report(self):
        rows = list(self.rows())
        assigned = sum(r["lock_s"]+r["unlock_s"] for r in rows)
        comparable = [r["estimated_saved_s"] for r in rows if r["estimated_saved_s"] is not None]
        # A missed preview or an inherited release still costs time. Avoid
        # extrapolating to groups without a same-recipient baseline.
        other = self.lock_time-assigned
        total = sum(comparable)-other if rows and len(comparable) == len(rows) else None
        return dict(shop=rounded(self.shop), actions={k: rounded(v) for k, v in self.actions.items()},
                    holds=rounded(dict(groups=len(rows), comparable=len(comparable), lock_s=self.lock_time,
                                       unassigned_lock_s=max(0., other), estimated_saved_s=total)))

    def export(self, folder, result):
        rows = list(self.rows())
        metrics = result.get("absorption")
        if metrics:
            require(len(rows) == metrics["groups"] and sum(r["donors"] for r in rows) == metrics["grouped"]
                    and round(self.lock_time, 3) == metrics["lock_s"]
                    and round(sum(r["hold_s"] for r in rows), 3) == metrics["grouped_s"],
                    "Inconsistent hold timings")
        if rows:
            write_csv(folder / "holds.csv", [rounded(r) for r in rows])
            write_csv(folder / "holds_by_size.csv", [rounded(r) for r in self.by_size(rows)])
        write(folder / "timing.json", self.report())


def rounded(row):
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}
