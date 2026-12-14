#!/usr/bin/env python3
"""N = 2048 pilot P3 loader (PILOT3_N2048.md).  Exploratory: nothing here is an adopted parameter set.
`import n2048_p3` INSTEAD OF n2048_p2 / n2048, before any other module of this directory.  n2048.py, n2048_p2.py,
tree_cert.py, centre_cert.py and extract_e1.py are not edited (row A uses the last three as they are).

Two changes to P2, neither to the solver:
(1) centre_cert.cabs_hi.  The pinned function is  IV(HI(iv.sqrt(x.n2())))  with  n2 = re * re + im * im.  mpmath's
    interval product re * re is the product of two unrelated intervals, so when re (or im) contains 0 its lower endpoint
    is negative; if both do, n2 has a negative lower endpoint and iv.sqrt raises ComplexResult.  This happens whenever an
    exact value is 0 (inputs supported on even powers: p3_even.py), not because any certificate condition fails.
    Replacement:  h = HI(n2) (a validated upper bound of re^2 + im^2 >= 0, asserted >= 0), result IV(HI(iv.sqrt(IV(h)))).
    cabs_hi is only ever used as an upper bound of |x|; sqrt is increasing, so this is an upper bound of |x| for every
    input, and it is THE SAME NUMBER as the pinned function returns whenever that one returns (the upper endpoint of
    iv.sqrt([a, b]) is the upward-rounded sqrt(b) in both).  It cannot turn a refusal into an acceptance on any input on
    which the pinned function returned.  ORIGINAL_CABS_HI keeps the pinned function for comparison.
(2) classify(): setup outcomes are separated into  certified / refused by a C0-C3 verdict / refused by a positivity
    precondition of the certificate programs / arithmetic exception.  mpmath's ComplexResult is a subclass of ValueError,
    so P2 (p2_setup.try_setup) and extract_e1.keygen_certified would have counted the exception of (1) as a refusal and
    redrawn.  No such event occurred in any archived P1 or P2 run (every archived refusal list is empty)."""
import traceback, os
import n2048_p2, n2048
import mpmath
from mpmath import iv
import centre_cert as cc, tree_cert as tc, extract_e1 as e1
ORIGINAL_CABS_HI = cc.cabs_hi
def cabs_hi(x):
    h = tc.HI(x.n2()); assert h >= 0
    return cc.IV(tc.HI(iv.sqrt(cc.IV(h))))
def patch(on=True): cc.cabs_hi = cabs_hi if on else ORIGINAL_CABS_HI
patch()
POSITIVITY = ("assert all(LO(x) > 0 for x in w)", 'assert LO(nd["minD11"]) > 0')        # tree_cert.py:97, centre_cert.py:49
# Added after the tag (P3 reader, E1): four further places where a leaf / pivot enclosure whose lower endpoint is not > 0
# raises without an assert (ZeroDivisionError or ComplexResult).  Same kind of event: the certificate could not establish
# positivity.  tree_cert.py:117, :128; centre_cert.py:74, :114.  Matched by source text, exception type restricted.
POSITIVITY_RAISE = ('res["leaf enclosure rel width max log2"]', "s = SIG / iv.sqrt(b)", 'g = [IV(1), IV(1)] if last else [iv.sqrt(nd["lam"][k]', "groot = iv.sqrt(lamroot / minleaf)")
def _site(e):
    """innermost frame of the traceback that lies in tree_cert.py or centre_cert.py"""
    fs = [f for f in traceback.extract_tb(e.__traceback__) if os.path.basename(f.filename) in ("tree_cert.py", "centre_cert.py")]
    return (fs[-1].line or "").strip() if fs else ""
def classify(key, seed=-1):
    """returns (state or None, record).  record["class"] in:
       'certified'                  setup returned (C0-C3 all hold)
       'refused: C0-C3 verdict'     setup raised ValueError('key not certified: {...}'); the verdicts are in the record
       'refused: positivity'        an interval lower bound that the certificate needs > 0 was not > 0 (two named asserts, four named raise sites)
       'arithmetic exception'       anything else (ComplexResult, ZeroDivisionError, other assertions, ...): NOT a refusal"""
    try: st = e1.setup(key, seed); return st, {"class": "certified", "cert": st["cert"]}
    except Exception as e:
        fr = traceback.extract_tb(e.__traceback__)[-1]; where = "%s:%d %s" % (os.path.basename(fr.filename), fr.lineno, (fr.line or "").strip()[:120])
        rec = {"exception": type(e).__name__, "message": str(e)[:400], "where": where}
        if type(e) is ValueError and str(e).startswith("key not certified"): rec["class"] = "refused: C0-C3 verdict"
        elif type(e) is AssertionError and any((fr.line or "").strip().startswith(p) for p in POSITIVITY): rec["class"] = "refused: positivity"
        elif isinstance(e, (ZeroDivisionError, ValueError)) and any(_site(e).startswith(p) for p in POSITIVITY_RAISE): rec["class"] = "refused: positivity"; rec["site"] = _site(e)[:120]
        else: rec["class"] = "arithmetic exception"
        return None, rec
