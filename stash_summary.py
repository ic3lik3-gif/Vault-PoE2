def summarize(tabs):
    """Combine item quantities across snapshots without merging unreadable stacks."""
    sources={}
    unknown=0
    for key,tab in tabs.items():
        for name,qty,*_ in tab['rows']:
            if qty<=0:continue
            if not name or name=='Unknown':
                unknown+=1
                continue
            by_tab=sources.setdefault(name,{})
            by_tab[key]=by_tab.get(key,0)+qty
    # The fifth column in the combined table is the number of source tabs.
    rows=[(name,sum(counts.values()),0,0,len(counts),0) for name,counts in sources.items()]
    return dict(name='All tabs',rows=rows,sources=sources,unknown=unknown,
                when=max((t['when'] for t in tabs.values()),default=0))
