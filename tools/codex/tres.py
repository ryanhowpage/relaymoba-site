import re, json, sys, os, subprocess
def parse_val(s):
    s = re.sub(r'(?:Ext|Sub)Resource\("([^"]+)"\)', r'"@\1"', s)
    s = re.sub(r'\bnull\b', 'null', s)
    try: return json.loads(s)
    except Exception: return s
def parse_tres(text):
    sections=[]; cur=None; lines=text.split('\n'); i=0
    while i<len(lines):
        ln=lines[i]
        if ln.startswith('['):
            m=re.match(r'\[(\w+)(.*)\]',ln); attrs=dict(re.findall(r'(\w+)="?([^" ]+)"?',m.group(2)))
            cur={'_kind':m.group(1),**{'_'+k:v for k,v in attrs.items()}}; sections.append(cur); i+=1; continue
        m=re.match(r'^(\w+) = (.*)$',ln)
        if m and cur is not None:
            k,v=m.groups()
            # multi-line: balance brackets/quotes
            def bal(x):
                depth=0; q=False; esc=False
                for c in x:
                    if esc: esc=False; continue
                    if c=='\\': esc=True; continue
                    if c=='"': q=not q; continue
                    if q: continue
                    if c in '[{(': depth+=1
                    if c in ']})': depth-=1
                return depth==0 and not q
            while not bal(v) and i+1<len(lines):
                i+=1; v+='\n'+lines[i]
            cur[k]=parse_val(v)
        i+=1
    return sections
def load_items(root, getter):
    items={}
    for name, text in getter():
        secs=parse_tres(text)
        res=[s for s in secs if s['_kind']=='resource']
        if not res or 'tier' not in res[0] and res[0].get('script')!='@1_item': continue
        r=res[0]
        if 'id' not in r: continue
        subs={s.get('_id'):s for s in secs if s['_kind']=='sub_resource'}
        if isinstance(r.get('active'),str) and r['active'].startswith('@'):
            a=subs.get(r['active'][1:]) or {}
            r['active']={k:v for k,v in a.items() if not k.startswith('_') and k!='script'}
        r.pop('script',None); r.pop('icon',None)
        items[r['id']]=r
    return items
