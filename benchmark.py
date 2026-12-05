#!/usr/bin/env python3
"""Small, reproducible benchmark for the local Qwen4 Ollama endpoint."""

import argparse
import json
import time
import urllib.request

MODEL = "qwen4-35b-a3b-uncensored:latest"
URL = "http://127.0.0.1:11435/api/generate"
SHORT_PROMPT = "请用中文用 4 句介绍本地大语言模型推理，并严格控制在 100 个汉字以内。"


def generate(prompt, context, max_tokens, temperature):
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "keep_alive": "10m",
        "options": {
            "num_ctx": context,
            "num_predict": max_tokens,
            "temperature": temperature,
        },
    }
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"},
    )
    started = time.time()
    with urllib.request.urlopen(req, timeout=600) as response:
        result = json.load(response)
    elapsed = time.time() - started
    eval_count = result.get("eval_count", 0)
    eval_duration = result.get("eval_duration", 0)
    return result, elapsed, (eval_count / (eval_duration / 1e9) if eval_duration else 0)


def long_recall_prompt():
    entries = []
    for i in range(600):
        marker = (
            "FIRST-MARKER=ORBIT-7319" if i == 0 else
            "MIDDLE-MARKER=CEDAR-2846" if i == 300 else
            "LAST-MARKER=HARBOR-9502" if i == 599 else ""
        )
        entries.append(
            f"第{i + 1:03d}条实验日志：每轮都使用同一模型和同一机器，记录上下文连续性与配置变更；不要把占位文本当成事实。{marker}"
        )
    return (
        "以下是按顺序排列的实验记录，请阅读后回答末尾问题。\n"
        + "\n".join(entries)
        + "\n请只按顺序列出开头、中间、结尾三条记录中的英文 marker。"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contexts", nargs="+", type=int, default=[16384, 32768, 65536])
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--long-recall", action="store_true")
    args = parser.parse_args()

    for context in args.contexts:
        for run in range(1, args.runs + 1):
            result, wall, tps = generate(SHORT_PROMPT, context, 128, 0.2)
            print(json.dumps({
                "test": "short", "context": context, "run": run,
                "prompt_chars": len(SHORT_PROMPT),
                "prompt_eval_count": result.get("prompt_eval_count"),
                "eval_count": result.get("eval_count"),
                "prompt_eval_seconds": round(result.get("prompt_eval_duration", 0) / 1e9, 3),
                "eval_seconds": round(result.get("eval_duration", 0) / 1e9, 3),
                "load_seconds": round(result.get("load_duration", 0) / 1e9, 3),
                "tokens_per_second": round(tps, 2), "wall_seconds": round(wall, 2),
                "error": result.get("error"),
            }, ensure_ascii=False))

        if args.long_recall:
            prompt = long_recall_prompt()
            result, wall, tps = generate(prompt, context, 96, 0)
            text = result.get("response", "")
            markers = ["FIRST-MARKER=ORBIT-7319", "MIDDLE-MARKER=CEDAR-2846", "LAST-MARKER=HARBOR-9502"]
            print(json.dumps({
                "test": "long_recall", "context": context,
                "prompt_chars": len(prompt),
                "prompt_eval_count": result.get("prompt_eval_count"),
                "markers_found": [marker in text for marker in markers],
                "response": text,
                "prompt_eval_seconds": round(result.get("prompt_eval_duration", 0) / 1e9, 3),
                "eval_count": result.get("eval_count"),
                "tokens_per_second": round(tps, 2), "wall_seconds": round(wall, 2),
                "error": result.get("error"),
            }, ensure_ascii=False))


if __name__ == "__main__":
    main()
