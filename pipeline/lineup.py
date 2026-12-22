"""Best possible lineup from a roster. Shared by build.py and newsletter_facts.py."""
ELIG_ORDER = ['0', '2', '4', '6', '16', '17', '23', '7']
def optimal(entries, slots):
    """Best possible lineup. Greedy fill by slot type is exact except for players eligible at two positional
    slots (QB/TE, RB/WR), so those few are tried in every position and the best total is kept."""
    import itertools
    def elig(e):
        el = set(e[3].split('.')) if e[3] else set()
        if el & {'2', '4', '6'}: el.add('23')  # FLEX takes any RB, WR or TE (ESPN slot 23 is dropped from eligibility lists)
        if len(e) > 1 and e[1] not in (20, 21, -1, None): el.add(str(e[1]))  # a slot he actually started in (e.g. Taysom Hill at TE)
        return el
    pool = sorted([(e[2], e[0], elig(e)) for e in entries], key=lambda x: -x[0])
    types = [sid for sid in ELIG_ORDER if int(slots.get(sid, 0)) > 0 and sid not in ('23', '7')]
    multi = [i for i, (_, _, el) in enumerate(pool) if len(el & set(types)) > 1][:6]
    def greedy(pl):
        used = set(); total = 0.0
        for sid in ELIG_ORDER:
            for _ in range(int(slots.get(sid, 0))):
                for k, (pts, pid, el) in enumerate(pl):
                    if k in used or sid not in el: continue
                    used.add(k); total += pts; break
        return total
    best = greedy(pool)
    for combo in itertools.product(*[sorted(pool[i][2] & set(types)) + [None] for i in multi]):
        pl = list(pool)
        for i, ch in zip(multi, combo):
            pts, pid, el = pl[i]
            pl[i] = (pts, pid, (el - set(types)) | ({ch} if ch else set()))
        best = max(best, greedy(pl))
    return best
