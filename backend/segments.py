from collections import Counter
def _mode(vs):
    counts=Counter(vs)
    return min(counts,key=lambda k:(-counts[k],k))
def _assign(xs, centers):
    groups=[[] for _ in centers]
    for i,x in enumerate(xs):
        j=min(range(len(centers)), key=lambda j:(sum(a!=b for a,b in zip(x,centers[j])),centers[j]))
        groups[j].append(i)
    return groups
def segments(rows):
    if not rows:
        return []
    xs=[r[:3] for r in rows]
    uniq=sorted(set(xs))
    k=min(3,len(uniq))
    centers=[uniq[0]]
    while len(centers)<k:
        rest=[u for u in uniq if u not in centers]
        centers.append(min(rest, key=lambda u:(-min(sum(a!=b for a,b in zip(u,c)) for c in centers),u)))
    for _ in range(50):
        groups=_assign(xs,centers)
        new=[]
        for g in groups:
            if not g:
                continue
            c=tuple(_mode([xs[i][d] for i in g]) for d in range(3))
            if c not in new:
                new.append(c)
        if new==centers:
            break
        centers=new
    groups=_assign(xs,centers)
    ans=[]
    for j,g in enumerate(groups):
        if g:
            c=centers[j]
            ans.append((c[0],c[1],c[2],len(g),sum(rows[i][3] for i in g)))
    return sorted(ans,key=lambda g:g[:3])
