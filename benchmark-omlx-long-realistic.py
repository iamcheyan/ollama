#!/usr/bin/env python3
"""Context-size retrieval test with varied synthetic operational log entries."""
import json,time,urllib.request
from pathlib import Path
BASE='http://127.0.0.1:8000'; KEY=Path.home()/'.omlx/local-test-api-key'; MODEL='Qwen4-35B-A3B-4bit'
def req(path,payload=None,method=None,timeout=3600):
 h={'Authorization':'Bearer '+KEY.read_text().strip()}; data=json.dumps(payload).encode() if payload is not None else None
 if data is not None: h['Content-Type']='application/json'
 r=urllib.request.Request(BASE+path,data=data,headers=h,method=method)
 with urllib.request.urlopen(r,timeout=timeout) as x:return json.loads(x.read())
def main():
 import sys
 for ctx in map(int,sys.argv[1:] or [16384,32768,65536]):
  secret=f'BIRCH-{ctx}-K9Q2'; line_count=0; target_id=0
  def content(n):
   nonlocal line_count,target_id
   target_id=n//2; rows=[]
   statuses=('ok','retry','queued','complete','warning')
   for i in range(n):
    row=f'日志 {i:06d} | 时间 {(i*7)%86400:05d}s | 节点 node-{i%31:02d} | 状态 {statuses[i%5]} | 延迟 {(i*37)%1300}ms | 条目 {(i*53)%100000}。'
    if i==target_id: row+=f' 人工校验码 {secret}。'
    rows.append(row+'\n')
   rows.append(f'问题：日志 {target_id:06d} 中的人工校验码是什么？只输出校验码，不要解释。')
   return ''.join(rows)
  target=ctx-512; lo,hi=0,1
  def count(n):return req('/v1/tokenize',{'model':MODEL,'messages':[{'role':'user','content':content(n)}]})['count']
  while count(hi)<target:lo,hi=hi,hi*2
  while lo+1<hi:
   mid=(lo+hi)//2
   if count(mid)<=target:lo=mid
   else:hi=mid
  prompt=content(lo); tokens=count(lo); target_id=lo//2
  # Clear both prefix-cache tiers so each context pays full prefill cost.
  for endpoint in ['/admin/api/hot-cache/clear','/admin/api/ssd-cache/clear']:
   try:req(endpoint,{},method='POST')
   except Exception:pass
  req(f'/admin/api/models/{MODEL}/settings',{'max_context_window':ctx,'max_tokens':32,'enable_thinking':False},method='PUT')
  body={'model':MODEL,'messages':[{'role':'user','content':prompt}],'max_tokens':32,'temperature':0,'stream':False,'chat_template_kwargs':{'enable_thinking':False}}
  t=time.perf_counter()
  try:
   result=req('/v1/chat/completions',body); wall=round(time.perf_counter()-t,3);u=result.get('usage') or {}; answer=(result.get('choices') or [{}])[0].get('message',{}).get('content','').strip()
   out={'context':ctx,'prompt_tokens':tokens,'completion_tokens':u.get('completion_tokens'),'prompt_eval_seconds':u.get('prompt_eval_duration'),'prompt_tps':u.get('prompt_tokens_per_second'),'generation_seconds':u.get('generation_duration'),'generation_tps':u.get('generation_tokens_per_second'),'ttft_seconds':u.get('time_to_first_token'),'wall_seconds':wall,'answer_exact':answer==secret,'answer_contains_code':secret in answer,'answer':answer[:250],'error':result.get('error')}
  except Exception as e:
   out={'context':ctx,'prompt_tokens':tokens,'error':f'{type(e).__name__}: {e}'}
   if hasattr(e,'read'):out['error_body']=e.read().decode()[:2000]
  print(json.dumps(out,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
