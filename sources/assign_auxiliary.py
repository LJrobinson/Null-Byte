"""Optional joint assignment for the additional characters flagged in 1.101."""
import csv
import unicodedata as ud
from itertools import combinations
from collections import defaultdict
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csc_matrix
from build_pip_font import OUT, load_patterns

def canon(s):
    return ''.join(sorted(set(s)))

# Use the four corners as a dotted enclosure. The ezh family shares a
# top-right Shift pip and a right-hand pip for the caron.
fixed={'◌':'0268','₹':'012358','ſ':'067','ʻ':'023',
       'ʒ':'038','Ʒ':'0238','ǯ':'0358','Ǯ':'02358'}
relatives={'ĳ':'i','ŀ':'l','ŋ':'n','ŧ':'t','ǥ':'g'}
letters='ĕĩĭĳŀŋōŏŗŝţŧũŭǎǔǥǧǩǿȟẽ'
hints={0x0301:'25',0x0302:'135',0x0303:'0235',0x0304:'012',
       0x0306:'035',0x030C:'357',0x0327:'37'}

def solve():
    patterns=load_patterns()
    with (OUT/'extensions.csv').open(encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):
            patterns[r['character']]=r['positions']
    used=set(patterns.values())|set(fixed.values())|{'01468'}
    marks=[set(v) for k,v in patterns.items() if ud.category(k)=='Mn']
    rows=defaultdict(list)
    options=[]
    costs=[]
    for key in letters:
        dec=ud.normalize('NFD',key)
        ref=relatives.get(key,dec[0])
        lo=patterns[ref]
        hi=patterns[ref.upper()]
        prefer=set(hints.get(ord(dec[-1]),'4'))
        for n in range(1,7-len(lo)):
            for more in combinations(sorted(set('012345678')-set(hi)),n):
                x=canon(lo+''.join(more))
                y=canon(hi+''.join(more))
                if {x,y}&used:
                    continue
                for k in (key,x,y):
                    rows[k].append(len(costs))
                # Prefer open cells for combining marks and sparse shapes.
                hidden=sum(m<=set(p) for m in marks for p in (x,y))
                cost=12*hidden+4*(len(y)-4)**2+3*len(prefer-set(more))
                costs.append(cost+len(costs)*1e-6)
                options.append({key:x,key.upper():y})
    r,c=[],[]
    for i,columns in enumerate(rows.values()):
        r.extend([i]*len(columns))
        c.extend(columns)
    M=csc_matrix((np.ones(len(r)),(r,c)),shape=(len(rows),len(options)))
    lower=[int(k in letters) for k in rows]
    sol=milp(costs,integrality=1,bounds=Bounds(0,1),
             constraints=LinearConstraint(M,lower,1),options={'mip_rel_gap':0})
    assert sol.success,sol.message
    added=dict(fixed)
    for i in np.flatnonzero(sol.x>0.5):
        added.update(options[i])
    assert len(added)==52 and len(set(added.values())-set(patterns.values()))==52
    with (OUT/'auxiliary.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['unicode','character','positions','name'])
        for k,v in sorted(added.items()):
            w.writerow([f'U+{ord(k):04X}',k,v,ud.name(k)])
    print(sol.message)

if __name__=='__main__':
    solve()
