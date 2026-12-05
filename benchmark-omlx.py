#!/usr/bin/env python3
"""Reproducible oMLX decode-speed probe across model context limits.

This changes only the oMLX model's saved settings, never Ollama or Pi.
The model must already be downloaded. Requests stay on loopback.
"""
import argparse, json, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
BASE = "http://127.0.0.1:8000"
KEY_FILE = Path.home() / ".omlx/local-test-api-key"
REPO = "Qwen4-35B-A3B-4bit"

def request(path, payload=None, method=None, timeout=3600):
    headers = {"Authorization": "Bearer " + KEY_FILE.read_text().strip()} if KEY_FILE.exists() else {}
    data = json.dumps(payload).encode() if payload is not None else None
    if data is not None: headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp: return resp.read().decode()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs",type=int,default=3)
    ap.add_argument("--max-tokens",type=int,default=128)
    ap.add_argument("--contexts",type=int,nargs="+",default=[16384,32768,65536])
    a=ap.parse_args()
    model=urllib.parse.quote(REPO,safe="")
    for ctx in a.contexts:
        models=json.loads(request("/admin/api/models"))["models"]
        current=next(m for m in models if m["id"]==REPO)["settings"]
        payload={"max_context_window":ctx,"max_tokens":a.max_tokens,"enable_thinking":False}
        request(f"/admin/api/models/{model}/settings",payload,method="PUT")
        print(json.dumps({"event":"context","context":ctx,"previous":current.get("max_context_window")}),flush=True)
        for run in range(1,a.runs+1):
            messages=[{"role":"user","content":"请用中文简短说明，为什么软件测试要固定条件，并给一个实际例子。不要列思考过程。"}]
            body={"model":REPO,"messages":messages,"max_tokens":a.max_tokens,"temperature":0,
                  "stream":False,"chat_template_kwargs":{"enable_thinking":False}}
            started=time.perf_counter()
            raw=request("/v1/chat/completions",body)
            wall=time.perf_counter()-started
            response=json.loads(raw); usage=response.get("usage") or {}; choice=(response.get("choices") or [{}])[0]
            print(json.dumps({"event":"run","context":ctx,"run":run,"wall_seconds":round(wall,3),
                "prompt_tokens":usage.get("prompt_tokens"),"completion_tokens":usage.get("completion_tokens"),
                "prompt_eval_seconds":usage.get("prompt_eval_duration"),"prompt_tps":usage.get("prompt_tokens_per_second"),
                "generation_seconds":usage.get("generation_duration"),"generation_tps":usage.get("generation_tokens_per_second"),
                "ttft":usage.get("time_to_first_token"),"finish_reason":choice.get("finish_reason"),
                "error":response.get("error"),"preview":(choice.get("message") or {}).get("content","")[:70]},ensure_ascii=False),flush=True)
if __name__=="__main__": main()
