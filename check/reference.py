# SPDX-License-Identifier: MIT
# Atlas at the direction of Drake Stapleton
"""A separate NumPy version of the model. Reads a GGUF file and compares next-token scores.

The difference is the spread of the error over the spread of the scores. An F16 file may differ by 0.01%.
For Q8_0 and Q4_0 files the engine also rounds its inputs to 8 bits: the limit is 6%. On six prompts the same
measure gave 3.4% to 4.8% for this engine and 3.6% to 4.8% for llama.cpp 55070e61.

usage: reference.py MODEL.gguf SCORES.bin TOKEN TOKEN ...
"""
import struct, sys
import numpy as np

wide = [0]

def load(path):
    f = open(path, "rb"); rd = lambda s: struct.unpack("<" + s, f.read(struct.calcsize("<" + s)))[0]
    text = lambda: f.read(rd("Q"))
    num = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
    def val(t):
        if t == 8: return text()
        if t == 9:
            e, n = rd("I"), rd("Q"); return [val(e) for _ in range(n)]
        return rd(num[t])
    assert f.read(4) == b"GGUF" and rd("I") == 3
    nt, nk = rd("Q"), rd("Q"); kv = {}
    for _ in range(nk): k = text().decode(); kv[k] = val(rd("I"))
    info = []
    for _ in range(nt):
        name = text().decode(); shape = [rd("Q") for _ in range(rd("I"))]; info.append((name, shape, rd("I"), rd("Q")))
    al = kv.get("general.alignment", 32); base = (f.tell() + al - 1) // al * al; w = {}
    for name, shape, t, off in info:
        f.seek(base + off); n = int(np.prod(shape)); size = {0: n * 4, 1: n * 2, 8: n // 32 * 34, 2: n // 32 * 18, 3: n // 32 * 20}[t]
        b = np.frombuffer(f.read(size), np.uint8)
        if t < 2: x = b.view(("<f4", "<f2")[t]).astype(np.float64)
        else:
            b = b.reshape(n // 32, -1); half = b[:, :4 if t == 3 else 2].copy().view("<f2").astype(np.float64); q = b[:, half.shape[1] * 2:]
            if t == 8: x = q.view(np.int8) * half[:, :1]
            else: x = np.concatenate([q & 15, q >> 4], 1) * half[:, :1] + (half[:, 1:] if t == 3 else -8 * half[:, :1])
        w[name] = x.reshape(shape[::-1]); wide.append(t)
    return kv, w

def scores(kv, w, ids):
    g = lambda k: kv["llama." + k]
    d, H, K = g("embedding_length"), g("attention.head_count"), g("attention.head_count_kv"); hd = d // H; n = len(ids)
    norm = lambda x, s: x / np.sqrt((x * x).mean(-1, keepdims=True) + g("attention.layer_norm_rms_epsilon")) * s
    ang = np.outer(np.arange(n), g("rope.freq_base") ** (-np.arange(0, hd, 2) / hd)); turn = np.exp(1j * ang)
    def rope(x): z = (x[..., 0::2] + 1j * x[..., 1::2]) * turn[:, None]; return np.stack([z.real, z.imag], -1).reshape(x.shape)
    h = w["token_embd.weight"][ids]; mask = np.triu(np.full((n, n), -np.inf), 1)
    for l in range(g("block_count")):
        b = lambda s: w[f"blk.{l}.{s}.weight"]
        x = norm(h, b("attn_norm"))
        q = rope((x @ b("attn_q").T).reshape(n, H, hd)); k = rope((x @ b("attn_k").T).reshape(n, K, hd)); v = (x @ b("attn_v").T).reshape(n, K, hd)
        k, v = np.repeat(k, H // K, 1), np.repeat(v, H // K, 1)
        a = np.einsum("phd,qhd->hpq", q, k) / np.sqrt(hd) + mask; a = np.exp(a - a.max(-1, keepdims=True)); a /= a.sum(-1, keepdims=True)
        h = h + np.einsum("hpq,qhd->phd", a, v).reshape(n, d) @ b("attn_output").T
        x = norm(h, b("ffn_norm")); u = x @ b("ffn_gate").T
        h = h + (u / (1 + np.exp(-u)) * (x @ b("ffn_up").T)) @ b("ffn_down").T
    return norm(h[-1], w["output_norm.weight"]) @ w.get("output.weight", w["token_embd.weight"]).T

kv, w = load(sys.argv[1]); ids = [int(x) for x in sys.argv[3:]]
want = scores(kv, w, ids); got = np.fromfile(sys.argv[2], "<f4").astype(np.float64)
err = (got - want).std() / want.std() if got.size == want.size else float("inf")
ok = err < (0.06 if max(wide) > 1 else 1e-4) and got.argmax() == want.argmax()
print("PASS" if ok else "FAIL", f"scores={got.size} tokens={len(ids)} difference={err:.2e}; best token {got.argmax()} and {want.argmax()}")
sys.exit(0 if ok else 1)
