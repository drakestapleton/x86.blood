# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Drake Stapleton <drake@aienos.com>
# Atlas at the direction of Drake Stapleton
"""Runs the same model in NumPy over whole sequences with a causal mask, using complex numbers for the rotary step."""
import sys
import numpy as np

D = {}
for line in open(sys.argv[1]):
    f = line.rstrip("\n").split("|")
    if len(f) == 4:
        D.setdefault(f[0], []).append(np.array([float(x) for x in f[3].split()]).reshape(int(f[1]), int(f[2])))
bad = []


def near(name, got, want, tol=1e-9):
    got, want = np.asarray(got, float), np.asarray(want, float)
    if got.shape != want.shape or not np.all(np.abs(got - want) <= tol * (1 + np.abs(want))):
        bad.append(f"{name}: got {got.tolist()} want {want.tolist()}"[:400])


def true(name, c):
    if not c:
        bad.append(name)


E_ = D["table"][0]
rms = lambda x, s: x / np.sqrt(np.mean(x ** 2, -1, keepdims=True) + 1e-6) * s


def spin(x):
    z = x[..., ::2] + 1j * x[..., 1::2]
    z = z * np.exp(1j * np.arange(len(x))[:, None, None] / 10000 ** (np.arange(0, 4, 2) / 4))
    return np.stack([z.real, z.imag], -1).reshape(x.shape)


def model(tokens):
    x = E_[tokens]
    n = len(tokens)
    for i in range(3):
        a = rms(x, D["norm1"][i][0])
        q, k, v = ((a @ D[m][i].T).reshape(n, 4, 4) for m in "qkv")
        s = np.einsum("ihd,jhd->hij", spin(q), spin(k)) / 2 + np.where(np.tri(n, dtype=bool), 0, -np.inf)
        w = np.exp(s - s.max(-1, keepdims=True))
        w /= w.sum(-1, keepdims=True)
        x = x + np.einsum("hij,jhd->ihd", w, v).reshape(n, 16) @ D["o"][i].T
        b = rms(x, D["norm2"][i][0])
        g = b @ D["gate"][i].T
        x = x + (g / (1 + np.exp(-g)) * (b @ D["up"][i].T)) @ D["down"][i].T
    return rms(x, 1) @ E_.T


near("scores", D["scores"][0], model(D["tokens"][0][0].astype(int)))
t = [3, 1, 4]
for _ in range(9):
    t.append(int(model(np.array(t))[-1].argmax()))
near("written", D["written"][0][0], t)

print("\n".join(bad) if bad else "outside check passed")
sys.exit(1 if bad else 0)
