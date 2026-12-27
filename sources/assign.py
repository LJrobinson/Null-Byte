"""Optional design tool. Recompute the Latin extension CSV as a global assignment."""
from itertools import combinations
from collections import defaultdict, Counter
import csv
import unicodedata as ud
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp, linear_sum_assignment
from scipy.sparse import csc_matrix
from build_pip_font import load_patterns, OUT

def canon(s):
    return ''.join(sorted(set(s)))

def mirror(p):
    return canon('210543876'[int(i)] for i in p)

# Paired punctuation is reflected about the vertical axis. Dashes share a
# middle row. The two low quotation forms are vertically reflected.
fixed = {
    '‹':'0357', '«':'01357', '‘':'0136', '“':'01346',
    '‚':'0367', '„':'03467',
    '¢':'01347', '£':'03478', '¥':'02457', '€':'034567',
    '§':'01478', '©':'023568', '®':'01245', '°':'01235',
    '¶':'012457', '×':'02468', '÷':'13578', '™':'01258',
    '−':'03458', '–':'13457', '—':'034568',
    '¡':'0457', '¿':'234678', '·':'1345', '•':'123457', '…':'0678',
    '¨':'025', '¯':'0127', '´':'0258', '¸':'3567', 'ˆ':'135', 'ˇ':'357',
    '˘':'035', '˙':'0124', '˚':'0235', '˛':'3578', '˜':'0237', '˝':'1256',
    'ª':'0168', 'º':'0178',
    'ı':'016', 'ȷ':'0467', 'İ':'0146',
}
for left,right in ('‹›','«»','‘’','“”'):
    fixed[right]=mirror(fixed[left])
fixed={k:canon(v) for k,v in fixed.items()}

# Retain the same Shift position and the same accent overlay in both cases.
related={'ß':'s','æ':'a','ð':'d','ø':'o','þ':'p','đ':'d','ħ':'h','ł':'l','œ':'o'}
hint = {
    0x300:'03',0x301:'25',0x302:'135',0x303:'0235',0x304:'012',0x306:'035',
    0x307:'1',0x308:'02',0x30a:'0145',0x30b:'12',0x30c:'357',
    0x326:'67',0x327:'37',0x328:'78',
}

def assign():
    ascii_map=load_patterns()
    core={chr(int(line.split()[0],16)) for line in (OUT/'GF_Latin_Core.nam').read_text().splitlines() if line.startswith('0x')}
    orig={**ascii_map,**fixed}
    dup={v:[k for k,p in orig.items() if p==v] for v,n in Counter(orig.values()).items() if n>1}
    assert not dup,dup
    used=set(orig.values())
    # Reserve four-pip signatures where possible. Their fallback overlays
    # cannot be completely obscured by any one spacing character.
    marks=sorted(c for c in core if ud.category(c)=='Mn')
    candidates=[''.join(p) for n in (4,5) for p in combinations('012345678',n)
                if not any(set(p)<=set(q) for q in used)]
    def distance(mark,p):
        h=set(hint[ord(mark)])
        away=sum((int(v)//3 if ord(mark)<0x326 else 2-int(v)//3) for v in p)
        return 10*len(h-set(p))+away*2
    rows,cols=linear_sum_assignment([[distance(k,p) for p in candidates] for k in marks])
    overlays={marks[i]:candidates[j] for i,j in zip(rows,cols)}
    lower=sorted(k for k in core-orig.keys() if ud.category(k)=='Ll')
    pairs=[]
    costs=[]
    constraints=defaultdict(list)
    for key in lower:
        upper='ẞ' if key=='ß' else key.upper()
        dec=ud.normalize('NFD',key)
        parent=related.get(key,dec[0])
        base=ascii_map[parent]
        cap=ascii_map[parent.upper()]
        prefer=set(hint.get(ord(dec[-1]),'4'))
        for count in [1,2,3]:
            for add in combinations(sorted(set("012345678")-set(cap)),count):
                lo,hi=canon(base+''.join(add)),canon(cap+''.join(add))
                if lo in used or hi in used or any(set(p)<=set(hi) for p in overlays.values()):
                    continue
                for constraint in (key,lo,hi):
                    constraints[constraint].append(len(costs))
                # Prefer shared accent positions and sparse, balanced shapes.
                error=len(prefer-set(add))/len(prefer)
                cost=[0,0,3,11][count]+error*8
                cost+=sum(abs(sum((int(x)%3-1,int(x)//3-1)[axis] for x in lo)) for axis in (0,1))*0.1
                costs.append(cost+len(costs)*1e-7)
                pairs.append({key:lo,upper:hi})
    row=[];col=[]
    for i,indices in enumerate(constraints.values()):
        row.extend([i]*len(indices));col.extend(indices)
    matrix=csc_matrix((np.ones(len(row)),(row,col)),shape=(len(constraints),len(costs)))
    mins=[int(k in lower) for k in constraints]
    fit=milp(costs,integrality=1,bounds=Bounds(0,1),constraints=LinearConstraint(matrix,mins,1),
             options={'time_limit':30,'mip_rel_gap':0.01})
    assert fit.x is not None,fit.message
    added=dict(fixed)
    for i in np.where(fit.x>0.5)[0]:
        added.update(pairs[i])
    assert len(added)==209 and len(set(added.values())-set(ascii_map.values()))==209
    added.update(overlays)
    added['\u00a0']=''
    assert core==set(ascii_map)|set(added) and set(ascii_map).isdisjoint(added)
    print('Extended pairs',len(lower),'additional spacing characters',len(fixed),
          'mark shapes',Counter(len(added[k]) for k in marks),'MILP',fit.message)
    with (OUT/'extensions.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['unicode','character','positions','name'])
        for k,p in sorted(added.items()):
            w.writerow([f'U+{ord(k):04X}',k,p,ud.name(k)])

if __name__=='__main__':
    assign()
