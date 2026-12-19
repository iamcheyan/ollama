import argparse, base64, json, time, urllib.request, urllib.error
from pathlib import Path

p=argparse.ArgumentParser(); p.add_argument('--engine',choices=['muse','qwen'],required=True); p.add_argument('--out',required=True); a=p.parse_args()
port,model=(8004,'glimmer_1_5') if a.engine=='muse' else (8002,'mlx-community/Qwen4-35B-A3B-6bit')
cases=[('text',None,'用中文写一篇约 400 字的科普文章，解释潮汐是如何形成的，列举三个例子。'),('receipt','receipt.jpg','读出收据的小计、税额和合计，分别用数字列出。'),('error','python_errors.jpg','指出截图中的异常名称、发生位置和错误原因，并给出修复方法。'),('chart','chart.jpg','描述图表坐标轴、每条线的整体趋势；不确定的数字不要猜。'),('street','street.jpg','描述图片中的街景、行人、车辆和可辨认的招牌，不要猜具体地点。'),('dashboard','ui_dashboard.jpg','列出截图中可见的主要界面区域和图表。')]
root=Path(__file__).resolve().parent / 'images'; output=Path(a.out); output.parent.mkdir(parents=True,exist_ok=True)
for case,img,prompt in cases:
 for run in range(1,4):
  content=prompt
  if img: content=[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':'data:image/jpeg;base64,'+base64.b64encode((root/img).read_bytes()).decode()}}]
  body={'model':model,'messages':[{'role':'user','content':content}],'temperature':0,'max_tokens':512,'stream':True,'stream_options':{'include_usage':True}}
  if a.engine=='muse': body['reasoning_effort']='low'
  req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'}); t=time.monotonic(); first=None; last=None; first_content=None; result=''; reasoning=''; usage=None; err=None
  try:
   with urllib.request.urlopen(req,timeout=300) as resp:
    for line in resp:
     if not line.startswith(b'data:'): continue
     data=line[5:].strip()
     if data==b'[DONE]': break
     if not data: continue
     d=json.loads(data); usage=d.get('usage') or usage
     for choice in d.get('choices',[]):
      delta=choice.get('delta',{}); token=delta.get('content') or ''; think=delta.get('reasoning_content') or delta.get('reasoning') or ''
      if token or think:
       now=time.monotonic(); first=first or now; last=now; result+=token; reasoning+=think
       if token and first_content is None: first_content=now
  except Exception as e: err=str(e)
  end=time.monotonic(); record={'engine':a.engine,'case':case,'run':run,'prompt':prompt,'elapsed':round(end-t,3),'ttft':round(first-t,3) if first else None,'first_content':round(first_content-t,3) if first_content else None,'decode_seconds':round(last-first,3) if first and last else None,'usage':usage,'answer':result,'reasoning':reasoning,'error':err}
  with output.open('a') as f: f.write(json.dumps(record,ensure_ascii=False)+'\n')
  print(json.dumps({k:v for k,v in record.items() if k not in ('answer','reasoning','prompt')},ensure_ascii=False),flush=True)
