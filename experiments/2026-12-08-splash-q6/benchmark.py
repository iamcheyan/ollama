"""Small repeatable, sequential Q6 benchmark; never changes the running server."""
import argparse
import datetime
import json
from pathlib import Path
import time
import urllib.request

PROMPTS = {
    'python': 'Write Python code only. Implement an LRUCache using collections.OrderedDict, with get and put methods, capacity validation, and a small usage example. Include clear docstrings.',
    'typescript': 'Write TypeScript code only. Implement an async retry function with exponential backoff, maximum attempts, an AbortSignal, and a short usage example.',
    'chinese': '请用中文详细解释在本地运行大模型时，首 token 延迟、输入预填充速度、输出生成速度与并发总吞吐的区别。每个概念给一个具体例子。',
}

def status(base):
    with urllib.request.urlopen(base + '/status', timeout=5) as response:
        return json.load(response)

def snapshot(s):
    return {
        'memory_pressure': s['memory_pressure'], 'thermal_state': s['thermal_state'],
        'memory_actual': s['memory_actual'],
        'streamed_table': {k: s['streamed_table'].get(k) for k in ('cache_bytes', 'table_bytes', 'read_bytes')},
        'build': s['identity']['cache']['build_id'],
        'maximum_context_tokens': s['maximum_context_tokens'],
    }

def run(base, prompt):
    before = status(base)
    if before['active_requests'] or before['scheduler']['queued']:
        raise RuntimeError('Server busy; benchmark stopped to avoid interfering with agent requests')
    data = {'model': 'mlx-community/Qwen4-35B-A3B-6bit',
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': 384, 'temperature': 0, 'reasoning_effort': 'none',
            'stream': True, 'stream_options': {'include_usage': True}}
    request = urllib.request.Request(base + '/v1/chat/completions',
        data=json.dumps(data).encode(), headers={'Content-Type': 'application/json'})
    start = time.monotonic()
    first = None
    parts, usage, finish = [], None, None
    with urllib.request.urlopen(request, timeout=120) as response:
        for line in response:
            line = line.decode().strip()
            if not line.startswith('data: ') or line == 'data: [DONE]':
                continue
            chunk = json.loads(line[6:])
            if chunk.get('usage'): usage = chunk['usage']
            for choice in chunk.get('choices', []):
                content = choice.get('delta', {}).get('content')
                if content:
                    if first is None: first = time.monotonic()
                    parts.append(content)
                if choice.get('finish_reason'): finish = choice['finish_reason']
    elapsed = time.monotonic() - start
    after = status(base)
    clean = after['requests']['submitted'] - before['requests']['submitted'] == 1
    b, a = before['metrics'], after['metrics']
    wall = a['decode_wall_ms'] - b['decode_wall_ms']
    count = a['decode_output_tokens'] - b['decode_output_tokens']
    drafted = a['drafted_tokens'] - b['drafted_tokens']
    accepted = a['accepted_draft_tokens'] - b['accepted_draft_tokens']
    return {'seconds': elapsed, 'ttft_seconds': None if first is None else first - start,
        'usage': usage, 'finish_reason': finish, 'uncontended': clean,
        'decode_tokens_per_second': count * 1000 / wall if clean and wall > 0 else None,
        'drafted': drafted, 'accepted': accepted,
        'table_read_bytes': after['streamed_table']['read_bytes'] - before['streamed_table']['read_bytes'],
        'after': snapshot(after), 'text': ''.join(parts)}

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--rounds', type=int, default=2)
    parser.add_argument('--base', default='http://127.0.0.1:8002')
    args = parser.parse_args()
    with args.output.open('a') as output:
        for repeat in range(args.rounds):
            for name, prompt in PROMPTS.items():
                record = {'label': args.label, 'round': repeat + 1, 'task': name,
                    'time': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    'prompt': prompt, **run(args.base, prompt)}
                output.write(json.dumps(record, ensure_ascii=False) + '\n')
                output.flush()
                print(json.dumps({k: record[k] for k in ('label', 'round', 'task', 'seconds', 'ttft_seconds', 'decode_tokens_per_second', 'uncontended') }), flush=True)
