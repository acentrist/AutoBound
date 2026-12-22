"""The supported visible session and the evidence needed to accept a controller result."""

BUILD = "27477013"
MOD = "AutoBound"
CONTROLS_VERSION = 2
PAID_SLOTS = 8
FAVORITES_PER_PAGE = 12

# A still-enabled button alone is insufficient evidence that a Nudge went unused.
NUDGE_MIN_FRAMES = 12
NUDGE_MIN_SECONDS = 1.5


def adapter_profile():
    """Supply the same reviewed limits to initial launch, continuation and journal checks."""
    return dict(hp=7, gold=550, essence=2, freeRedraws=2, paidSlots=PAID_SLOTS,
                lastDiscount=50, favoritesPerPage=FAVORITES_PER_PAGE,
                nudgeMinFrames=NUDGE_MIN_FRAMES, nudgeMinSeconds=NUDGE_MIN_SECONDS)
