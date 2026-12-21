"""Shared assertion counters for observational audit reports."""
import math
from collections import Counter


def equivalent(actual, expected):
    if type(expected) in (float, int):
        return type(actual) in (int, float) and math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-25)
    return actual == expected and type(actual) is type(expected)


class Checks:
    def __init__(self):
        self.totals = Counter()
        self.failures = Counter()
        self.examples = []

    def check(self, suite, at, actual, expected):
        self.totals[suite] += 1
        if not equivalent(actual, expected):
            self.failures[suite] += 1
            if self.failures[suite] <= 10:
                self.examples.append(dict(suite=suite, at=at, actual=actual, expected=expected))

    def fields(self, suite, at, row, expected):
        for key, value in expected.items():
            self.check(suite, f"{at}/{key}", row.get(key), value)

    def report(self):
        return dict(checks=sum(self.totals.values()), failed=sum(self.failures.values()),
                    totals=dict(self.totals), failures=dict(self.failures), examples=self.examples)
