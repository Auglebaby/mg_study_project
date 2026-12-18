"""Timing summaries used by both production-like and offline comparisons."""
import math

def summarize(samples):
    if not samples:
        raise ValueError("samples must be non-empty")
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x <= 0 for x in samples):
        raise ValueError("samples must be finite positive numbers")
    s=sorted(samples)
    n=len(s)
    mid=n//2
    median=s[mid] if n%2 else (s[mid-1]+s[mid])/2
    p95=s[(95*n+99)//100-1]
    return {"n":n,"median_ms":median,"p95_ms":p95}

def speedup(before,after):
    if len(before)!=len(after):
        raise ValueError("sample counts must match")
    old,new=summarize(before),summarize(after)
    return {key:old[key]/new[key] for key in ('median_ms','p95_ms')}
