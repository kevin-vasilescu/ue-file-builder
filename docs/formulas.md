# Formulas

All worked values below are tested in `tests/test_core.py` and recomputed independently in `tools/independent_check.py`.

## Risk score and level

score = severity x probability, from 1 to 25. ACCEPTABLE when score <= acceptable_max (default 4), UNACCEPTABLE when score >= unacceptable_min (default 10), otherwise TOLERABLE. Example: severity 5, probability 3 gives 15, UNACCEPTABLE. Thresholds are illustrative defaults.

## Discovery probability

discovery_probability(p, n) = 1 - (1 - p)^n. Example: p = 0.1, n = 15 gives 1 - 0.9^15 = 0.794109.

## Participants needed

n = ceil(round(ln(1 - confidence) / ln(1 - p), 9)). The rounding guards against floating-point noise just above an integer. Examples: p = 0.1 at 0.95 gives 29; p = 0.05 at 0.95 gives 59.

## Zero-event upper bound

bound = 1 - (1 - confidence)^(1/n). Example: n = 15 at 0.95 gives 0.1810; n = 59 gives 0.0495 and n = 58 gives 0.0503.

## Wilson interval

With z the two-sided normal quantile, p = k/n, denom = 1 + z^2/n, centre = (p + z^2/(2n))/denom and half = z x sqrt(p(1-p)/n + z^2/(4n^2))/denom. Example: 1 of 15 gives [0.0119, 0.2982]; 1 of 6 gives [0.0301, 0.5635].

The report uses the exact zero-event bound whenever there are no use-error events (use errors plus assists), and the Wilson interval otherwise. Both assume independent participants.
