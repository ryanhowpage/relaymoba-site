import re, json
def parse_val(s):
    if s.startswith("PackedStringArray(") and s.endswith(")"):
        return json.loads("[" + s[len("PackedStringArray("):-1] + "]")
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
