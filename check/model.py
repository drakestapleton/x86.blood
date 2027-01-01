# SPDX-License-Identifier: MIT
# Atlas at the direction of Drake Stapleton
"""Check the engine against outside references saved in this folder, and against damaged files.

usage: model.py PART PROGRAM Q8.gguf F16.gguf [RUNNER]
  tokens   216 texts against Hugging Face's tokenizers 0.23.3 (tokens.jsonl)
  answers  whole answers against llama.cpp 55070e61 with the same F16 file (answers.jsonl)
  scores   next-token scores against a separate NumPy model (reference.py), and the same bytes on Arm and x86 (scores.sha256)
  damage   broken files are refused, and a changed weight changes the scores
With a RUNNER, such as qemu-x86_64, a shorter set is used, because emulation is slow.
"""
import concurrent.futures as cf, hashlib, json, os, pathlib, subprocess, sys, tempfile
part, prog, q8, f16, *run = sys.argv[1:]; here = pathlib.Path(__file__).parent
def blood(model, *a, text=True): return subprocess.run([*run, prog, "--model", model, *a], capture_output=True, text=text)
def done(ok, what): print("PASS" if ok else "FAIL", what); sys.exit(not ok)
lines = lambda n: [json.loads(x) for x in open(here / n, encoding="utf-8")]
if part == "tokens":
    cases = lines("tokens.jsonl")[:: 9 if run else 1]
    one = lambda c: blood(q8, "--raw", "--tokens", "--prompt", c[0]).stdout.split() == [str(i) for i in c[1]]
    with cf.ThreadPoolExecutor(4) as ex: good = sum(ex.map(one, cases))
    done(good == len(cases), f"tokenizer: {good} of {len(cases)} texts give the original tokenizer's numbers")
if part == "answers":
    cases = lines("answers.jsonl"); n = "4" if run else "48"
    if run: cases = cases[4:5]
    def one(c): out = blood(f16, "--prompt", c[0], "--max-tokens", n).stdout[:-1]; return out == c[1] or (bool(run) and out != "" and c[1].startswith(out))
    with cf.ThreadPoolExecutor(3) as ex: good = sum(ex.map(one, cases))
    done(good == len(cases), f"answers: {good} of {len(cases)} are word for word those of llama.cpp")
with tempfile.TemporaryDirectory() as t:
    ask = ["--raw", "--prompt", "The capital of France is"] if run else ["--prompt", "Explain why the sky is blue, in 2 sentences."]
    def compare(model, ref):
        ids = blood(ref, *ask, "--tokens").stdout.split(); f = pathlib.Path(t, "scores"); f.write_bytes(blood(model, *ask, "--scores", text=False).stdout)
        return subprocess.run([sys.executable, here / "reference.py", ref, f, *ids], capture_output=True, text=True)
    if part == "scores":
        a = compare(f16, f16); b = compare(q8, q8); print("16-bit:", a.stdout.strip() or a.stderr[-300:]); print(" 8-bit:", b.stdout.strip() or b.stderr[-300:])
        sums = [hashlib.sha256(blood(m, "--raw", "--prompt", "The capital of France is", "--scores", text=False).stdout).hexdigest() for m in (f16, q8)]
        same = sums == (here / "scores.sha256").read_text().split(); print("  Arm and x86 give the same bytes:", same)
        done(a.returncode == 0 and b.returncode == 0 and same, "scores match the NumPy model, and Arm and x86 agree bit for bit")
    data = open(q8, "rb").read(); bad = pathlib.Path(t, "bad.gguf"); seen = []
    def refused(what, d):
        bad.write_bytes(d); r = blood(str(bad), *ask, "--max-tokens", "1"); ok = r.returncode == 2 and r.stderr.startswith("blood: "); seen.append(ok); print("  refused:" if ok else "  NOT REFUSED:", what, "-", r.stderr.strip()[:90])
    refused("not a model", b"hello" * 100); refused("cut short", data[: len(data) // 2]); refused("cut inside the vocabulary", data[:400000])
    refused("another architecture", data.replace(b"\x05\0\0\0\0\0\0\0llama", b"\x05\0\0\0\0\0\0\0mamba", 1)); refused("another tokenizer", data.replace(b"\x06\0\0\0\0\0\0\0smollm", b"\x06\0\0\0\0\0\0\0smollx", 1))
    refused("missing tensor", data.replace(b"blk.7.attn_q.weight", b"blk.7.attn_x.weight", 1))
    d = bytearray(data); at = len(d) - 20_000_000; d[at : at + 2_000_000] = bytes(2_000_000); bad.write_bytes(d); r = compare(str(bad), q8)
    caught = r.returncode == 1 and r.stdout.startswith("FAIL"); print("  changed weights:", r.stdout.strip()[:110]); done(all(seen) and caught, "damaged files are refused and changed weights are caught")
