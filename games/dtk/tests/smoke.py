"""Start as Gongsun Zan and reach the city through normal input."""

import hashlib
import re

from common import replay as runs
from ..generate import package_assets


def key(t, scan):
    return f"{t} k {scan} 1\n{t+5} k {scan} 0\n"


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t+6} m {x} {y} {button}\n{t+14} m {x} {y} 0\n"


START = key(250, 1) + "500 f\n1000 f\n"
NEW = (START + click(1100, 365, 180) + "1410 f\n" + click(1500, 449, 150)
       + "1700 f\n" + click(1800, 444, 119) + "2150 f\n"
       + key(2210, 28) + key(2300, 28) + "2400 f\n")


def frame(run, tick, expected):
    digest = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if digest != expected:
        raise AssertionError(f"Frame {tick} changed: {digest}")


def campaign(exe, game, work, tail):
    run = runs.directory(work, "campaign-")
    package_assets(game, run)
    trace = runs.replay(exe, run, NEW + tail)
    if "logo 91 frames" not in trace or not re.search(r"peak=[1-9]\d* pcm=\d+ midi=[1-9]", trace):
        raise AssertionError(trace)
    frame(run, 500, "d7de12c3f65c1ae6f10c8eb8961750b0a038ec3722300e4d10b14184217b1a80")
    frame(run, 1000, "a3c2ba354d8b383a42e423c228e11686cad70d9fbfd69e6ee0d686aec14c4eca")
    frame(run, 1410, "9920ce24d4d288002bbeb68b73d1ef40260b37c2752e31b4145822d5ae20f081")
    frame(run, 1700, "8f61f145f9ebc5ffd42c2bf29fb78c9ffeaee6a9f4a3918b9008f58dfd790e87")
    frame(run, 2150, "2d65e2afb05a5f42a1c9d1668acd2a5c76b1bcc90aefc4f13ff87a73da7ed289")
    frame(run, 2400, "728a53f03fadd89be8bc2d6fb8ef4bbd5cf0f9122d2dbf8d532280b03c8fab7d")
    return run


def check(exe, game, work):
    campaign(exe, game, work, "2420 q\n")
