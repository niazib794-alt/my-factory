import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pin_copy as P
ok = 0
for niche in P.NICHES:
    for trade in P.TRADE_PAIN:
        h = P.headings(niche, trade)
        assert h["headline_a"] and h["headline_b"] and h["sub"]
        assert "Gripco" in h["badge"]
        if niche == "job_costing":
            assert P.TRADE_PAIN[trade] in h["headline_a"], (trade, h["headline_a"])
        assert P.TRADE_LABEL[trade] in h["headline_b"]
        ok += 1
assert P.discount_callout(19.99) == "LAUNCH PRICE $19.99"
assert P.discount_callout(19.99, 39.00) == "49% OFF: $19.99 (was $39.00)"
assert P.discount_callout(29, 29) == "LAUNCH PRICE $29.00"
assert P.discount_callout(29, 20) == "LAUNCH PRICE $29.00"
try:
    P.discount_callout(0); raise AssertionError("zero price accepted")
except ValueError:
    pass
print(f"PASS {ok} niche x trade combinations; discount callouts correct (no invented 'was' price)")
