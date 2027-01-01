<p align="center">
  <img src="media/brand/banner.webp" alt="x86.blood: an electrified blood drop with a blue Omega core. A transformer written in Blood, compiled by Omega for x86-64." width="100%">
</p>
<p align="center">
  <img src="media/brand/badge-license.png" alt="License: MIT" height="28">
  <a href="https://github.com/drakestapleton/omega-mv"><img src="media/brand/badge-compiler.png" alt="Compiler: Omega 2.1.7" height="28"></a>
  <a href="#run-it"><img src="media/brand/badge-gpu.png" alt="CPU: x86-64" height="28"></a>
  <a href="#whats-in-it"><img src="media/brand/badge-api.png" alt="Language: Blood" height="28"></a>
  <a href="#the-checks"><img src="media/brand/badge-coldstart.png" alt="Checks: match NumPy" height="28"></a>
  <img src="media/brand/badge-decode.png" alt="Binary: 51 KB" height="28">
</p>

# x86.blood: a transformer in Blood, compiled by Omega for x86-64

A small decoder-only transformer, the model shape behind today's LLMs, written entirely in [Blood](#how-it-works) and built by the Omega compiler into one static 51 KB binary for x86-64 Linux. It runs one token at a time with a key and value cache.

<img src="media/brand/header-serve.png" alt="" width="100%">

## Run it

On x86-64 Linux, with `python3` and NumPy for the outside check:

```sh
git clone https://github.com/drakestapleton/omega-mv
git -C omega-mv checkout ded69d01   # Omega 2.1.7
git clone https://github.com/drakestapleton/x86.blood && cd x86.blood
OMC=$PWD/../omega-mv/seed/out/omc-x86_64 sh run.sh
```

<img src="media/brand/header-scoreboard.png" alt="" width="100%">

## The checks

| Check | Result |
|---|---|
| Model checks, Intel Xeon, 2026-12-31 | **11 of 11** pass |
| Same math written separately in Python with NumPy | matches to **nine decimal places** |
| Program | one static binary, **51 KB** |

<img src="media/brand/header-models.png" alt="" width="100%">

## What's in it

| File | What it does |
|---|---|
| `lib/ml/gpt.blood` | the transformer: RMS norm, attention with rotary positions, gated feed-forward, key and value cache |
| `lib/ml/mat.blood` | matrices and matrix products |
| `lib/ml/soft.blood` | softmax and activations |
| `lib/core/fmath.blood`, `lib/core/rng.blood` | math functions and random numbers |
| `checks/ml/gpt.blood` | builds a model, runs tokens through it, prints every result |
| `verify/ml_gpt.py` | recomputes the same model in NumPy and compares |

<img src="media/brand/header-how.png" alt="" width="100%">

## How it works

```mermaid
flowchart LR
  B["Blood source"] --> O(["omc<br/>Omega compiler"])
  O --> X["x86-64 binary"]
  X --> T["tokens"]
```

Blood is a small systems language with checked ownership. Omega compiles it directly to x86-64 machine code.

<img src="media/brand/header-more.png" alt="" width="100%">

## Up next

1. Load trained weights.
2. Speed up the matrix products with AVX.
3. Serve it behind an OpenAI-style endpoint.

<img src="media/brand/header-license.png" alt="" width="100%">

## License and Attribution

MIT License. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Intel and AMD are trademarks of their owners. x86.blood is an independent project by Drake Stapleton.
