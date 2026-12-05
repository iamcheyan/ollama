#!/usr/bin/env python3
"""Long-context retrieval smoke test for oMLX Qwen4.
Builds prompts near each requested context size using the model's own tokenizer,
places one marker in the middle, and records exact recall and server timings.
"""
import json, time, urllib.request
from pathlib import Path
BASE='http://127.0.0.1:8000'
KEY=Path.home()/'.omlx/local-test-api-key'
MODEL='Qwen4-35B-A3B-4bit'
def req(path,payload=None,method=None,timeout=3600):
    headers={'Authorization':'Bearer '+KEY.read_text().strip()}
    data=json.dumps(payload).encode() if payload is not None else None
    if data is not None: headers['Content-Type']='application/json'
    r=urllib.request.Request(BASE+path,data=data,headers=headers,method=method)
    with urllib.request.urlopen(r,timeout=timeout) as x: return json.loads(x.read())
def prompt_for(ctx):
    target=ctx-512
    marker=f'MLX-KEY-{ctx}-A7F3'
    line='记录：系统状态正常，接口响应稳定，任务队列无积压。\n'
    def make(n):
        rows=[line]*n
        if rows: rows[n//2]=f'第 {n//2+1} 条关键记录：校验码是 {marker}。\n'
        rows.append(f'请只回答中间关键记录的校验码，不要解释：{marker}\n')
        return ''.join(rows)
    lo,hi=0,1
    def count(n): return req('/v1/tokenize',{'model':MODEL,'messages':[{'role':'user','content':make(n)}]})['count']
    while count(hi)<target: lo,hi=hi,hi*2
    while lo+1<hi:
        mid=(lo+hi)//2
        if count(mid)<=target: lo=mid
        else: hi=mid
    content=make(lo)
    actual=count(lo)
    return marker,content,actual
def main():
    import sys
    contexts=[int(x) for x in sys.argv[1:]] or [16384,32768,65536]
    for ctx in contexts:
        marker,content,tokens=prompt_for(ctx)
        settings={'max_context_window':ctx,'max_tokens':64,'enable_thinking':False}
        req(f'/admin/api/models/{MODEL}/settings',settings,method='PUT')
        body={'model':MODEL,'messages':[{'role':'user','content':content}],
              'max_tokens':64,'temperature':0,'stream':False,
              'chat_template_kwargs':{'enable_thinking':False}}
        start=time.perf_counter()
        try:
            result=req('/v1/chat/completions',body)
            wall=time.perf_counter()-start
            usage=result.get('usage') or {}
            text=(result.get('choices') or [{}])[0].get('message',{}).get('content','').strip()
            record={'context':ctx,'prompt_tokens_local_tokenizer':tokens,'completion_tokens':usage.get('completion_tokens'),
                    'prompt_eval_seconds':usage.get('prompt_eval_duration'),'prompt_tps':usage.get('prompt_tokens_per_second'),
                    'generation_seconds':usage.get('generation_duration'),'generation_tps':usage.get('generation_tokens_per_second'),
                    'ttft_seconds':usage.get('time_to_first_token'),'wall_seconds':round(wall,3),
                    'recall_exact':marker in text,'answer':text[:120],'error':result.get('error')}
        except Exception as e:
            record={'context':ctx,'prompt_tokens_local_tokenizer':tokens,'error':f'{type(e).__name__}: {e}'}
            if hasattr(e,'read'): record['error_body']=e.read().decode()[:1500]
        print(json.dumps(record,ensure_ascii=False),flush=True)
if __name__=='__main__': main()
