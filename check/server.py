# SPDX-License-Identifier: MIT
# Atlas at the direction of Drake Stapleton
"""Start the server, talk to it the way client programs do, and check every answer.

usage: server.py [RUNNER ...] PROGRAM MODEL.gguf
"""
import http.client, json, socket, subprocess, sys, time

*cmd, model = sys.argv[1:]
with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
srv = subprocess.Popen([*cmd, "--model", model, "--serve", str(port), "--context", "512"], stderr=subprocess.PIPE)
bad = 0
def check(name, ok, seen=""):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", name, "" if ok else repr(seen)[:300], flush=True)
def ask(method, path, body=None, raw=False):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    c.request(method, path, body if isinstance(body, (bytes, str, type(None))) else json.dumps(body)); r = c.getresponse(); d = r.read()
    return r.status, (d if raw else json.loads(d))
def chat(text, **kw): return ask("POST", "/v1/chat/completions", {"messages": [{"role": "user", "content": text}], "max_tokens": 24, **kw})
def stream(path, body):
    s, d = ask("POST", path, {**body, "stream": True}, raw=True)
    ev = d.decode().split("\n\n"); assert s == 200 and ev[-1] == "" and ev[-2] == "data: [DONE]", d
    return [json.loads(e[6:]) for e in ev[:-2]]
def wire(data):
    with socket.create_connection(("127.0.0.1", port), 30) as s:
        s.sendall(data); s.shutdown(socket.SHUT_WR); out = b""
        while (b := s.recv(65536)): out += b
        return out
try:
    for _ in range(300):
        try: h = ask("GET", "/health"); break
        except OSError: time.sleep(0.1)
    check("health", h[0] == 200 and h[1]["status"] == "ok" and h[1]["context"] == 512, h)
    check("model list", ask("GET", "/v1/models")[1]["data"][0]["id"] == h[1]["model"])
    s, page = ask("GET", "/", raw=True); check("chat page", s == 200 and page.startswith(b"<!doctype html>") and page.rstrip().endswith(b"</html>"), page[:80])
    Q = "What is the capital of France?"
    line = subprocess.run([*cmd, "--model", model, "--prompt", Q, "--max-tokens", "24"], capture_output=True, text=True).stdout[:-1]
    s, a = chat(Q); text = a["choices"][0]["message"]["content"]
    check("answer is the command line's answer", s == 200 and text == line and text.startswith("The capital of France is Paris"), (a, line))
    u = a["usage"]; check("token counts", u["prompt_tokens"] == 37 and 7 <= u["completion_tokens"] <= 24 and u["total_tokens"] == 37 + u["completion_tokens"], u)
    s, b = chat(Q); check("same question again: same answer, prompt read from memory", b["choices"][0]["message"]["content"] == text and b["usage"]["prompt_tokens_details"]["cached_tokens"] == 36, b)
    ev = stream("/v1/chat/completions", {"messages": [{"role": "user", "content": Q}], "max_tokens": 24, "stream_options": {"include_usage": True}})
    got = "".join(e["choices"][0]["delta"].get("content", "") for e in ev if e["choices"])
    check("streamed answer is the same", got == text and ev[0]["choices"][0]["delta"]["role"] == "assistant" and ev[-2]["choices"][0]["finish_reason"] in ("stop", "length") and ev[-1]["usage"]["completion_tokens"] == u["completion_tokens"], ev)
    s, a = chat(Q, stop=["Par", "xyz"]); check("stop word cuts the answer", a["choices"][0]["message"]["content"] == "The capital of France is " and a["choices"][0]["finish_reason"] == "stop", a)
    ev = stream("/v1/chat/completions", {"messages": [{"role": "user", "content": Q}], "stop": " France is P"})
    check("stop word across pieces, streamed", "".join(e["choices"][0]["delta"].get("content", "") for e in ev) == "The capital of", ev)
    s, a = chat(Q, max_tokens=3); check("length limit", a["choices"][0]["finish_reason"] == "length" and a["usage"]["completion_tokens"] == 3, a)
    s, a = ask("POST", "/v1/completions", {"prompt": "The opposite of hot is", "max_tokens": 4}); check("plain completion", s == 200 and a["choices"][0]["text"].startswith(" cold"), a)
    s, a = ask("POST", "/v1/chat/completions", {"max_completion_tokens": 24, "messages": [{"content": [{"type": "text", "text": "What is the capital "}, {"text": "of France?", "type": "text"}], "role": "user"}]})
    check("message given in parts", a["choices"][0]["message"]["content"] == text, a)
    r = [chat("Tell me a joke.", temperature=1.0, top_p=0.9, seed=s)[1]["choices"][0]["message"]["content"] for s in (7, 7, 8)]
    check("seeded random answers repeat", r[0] == r[1] and r[0] != r[2], r)
    s, a = ask("POST", "/v1/chat/completions", b'{"messages":[{"role":"user","content":"Repeat: \\ud83c\\udf89 \\u00e9 \\" \\\\ \\u0000 \xe4\xbd\xa0"}],"max_tokens":8}'); check("escapes and emoji accepted", s == 200, a)
    ev = stream("/v1/completions", {"prompt": "🎉🎉🎉🎉🎉🎉🎉🎉", "max_tokens": 12}); check("streamed emoji arrive whole", "\ufffd" not in "".join(e["choices"][0]["text"] for e in ev), ev)
    wrong = {"broken JSON": b'{"messages":[}', "text after the JSON": b'{"prompt":"a"} x', "no messages": b"{}", "message without content": b'{"messages":[{"role":"user"}]}', "unknown role": b'{"messages":[{"role":"cat","content":"x"}]}',
             "temperature 3": b'{"messages":[{"role":"user","content":"x"}],"temperature":3}', "max_tokens 0": b'{"messages":[{"role":"user","content":"x"}],"max_tokens":0}', "deep nesting": b"[" * 5000, "bad escape": b'{"prompt":"\\q"}', "messages as text": b'{"messages":"hi"}', "empty body": b""}
    for n, b in wrong.items():
        s, a = ask("POST", "/v1/chat/completions", b); check("refused: " + n, s == 400 and a["error"]["message"] != "", (s, a))
    s, a = chat("word " * 600); check("refused: prompt longer than the context", s == 400 and "context" in a["error"]["message"], a)
    check("wrong address", ask("GET", "/nothing")[0] == 404); check("wrong method", ask("GET", "/v1/chat/completions")[0] == 405)
    check("not HTTP", wire(b"hello\r\n\r\n").startswith((b"HTTP/1.1 404", b"HTTP/1.1 400")))
    check("body too large", wire(b"POST /v1/completions HTTP/1.1\r\nContent-Length: 99999999\r\n\r\n").startswith(b"HTTP/1.1 413"))
    check("header too large", b" 413 " in wire(b"GET / HTTP/1.1\r\nX: " + b"a" * 65530)[:20])
    with socket.create_connection(("127.0.0.1", port)) as c:
        b = json.dumps({"prompt": "Once", "stream": True, "max_tokens": 400}).encode(); c.sendall(b"POST /v1/completions HTTP/1.1\r\nContent-Length: %d\r\n\r\n" % len(b) + b); c.recv(100)
    check("still answers after a reader leaves early", chat(Q)[1]["choices"][0]["message"]["content"] == text)
    check("still running", srv.poll() is None)
finally:
    srv.kill(); srv.wait()
print("server checks:", "PASS" if not bad else f"{bad} FAILED"); sys.exit(bad > 0)
