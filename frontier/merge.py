"""frontier/*.jsonl -> ../frontier.jsonl. Stops on a row without an opened source, a bad kind, a dispute without two sides, or a duplicate id."""
import json,os,sys; H=os.path.dirname(os.path.abspath(__file__)); o=[];seen=set()
for f in ('motor','gear','legs','bench','vibration','edge'):
    p=f'{H}/{f}.jsonl'
    if not os.path.exists(p): print('waiting for',f); continue
    for l in open(p):
        r=json.loads(l); i=r['id']; assert i not in seen,i; seen.add(i); assert r['kind'] in('craft','settled','disputed','lost','open','ours'),i
        assert (r.get('source') or {}).get('words') and r['source'].get('url'),i+' has no words from a source'; assert r.get('where') and r.get('page_line'),i; assert r['kind']!='disputed' or (r.get('side_a') and r.get('side_b')),i
        r['source'].pop('saved',None); o.append(r)
open(H+'/../frontier.jsonl','w').write(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in o)); print(len(o),'rows',{k:sum(r['kind']==k for r in o) for k in('craft','settled','disputed','lost','open','ours')})
