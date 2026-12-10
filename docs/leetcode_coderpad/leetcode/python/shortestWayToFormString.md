---
title: shortestWayToFormString
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# shortestWayToFormString

```python
class Solution:
    def shortestWay(self, source: str, target: str) -> int:
        # at some location in target, targetIdx, we can only move forward
        #   as long as the next indexes are in some sourceIdx after current 
        
        targetIdx = 0
        nTarget = len(target)
        sourceCharToIdxs = defaultdict(list)
        for idx, c in enumerate(source):
            sourceCharToIdxs[c].append(idx)
        
        # continuously drag this along, finding the closest index 
        #   to our last seen one. Only increment resp if the next 
        #   idx is less than our current one
        # xyzxz
        # 0, 1, when we reach z the earliest index is 2 which is > 1
        #   so set lastSourceIdx = sourceCharToIdxs[z] and resp += 1
        lastSourceIdx = -1
        resp = 1
        
        for targetIdx, currTargetChar in enumerate(target):
            if currTargetChar not in sourceCharToIdxs:
                return(-1)
            
            # We want to find the first instance of an index as close
            #   to our current index as possible
            
            # turn this into bsearch
            i = 0
            sourceIdxs = sourceCharToIdxs[currTargetChar]
            while i < len(sourceIdxs) and sourceIdxs[i] <= lastSourceIdx:
                i += 1
            
            if i >= len(sourceIdxs):
                lastSourceIdx = sourceCharToIdxs[currTargetChar][0]
                resp += 1
            else:
                lastSourceIdx = sourceCharToIdxs[currTargetChar][i]
                
            # if currTargetCharIdx > lastSourceIdx:
            #     lastSourceIdx = sourceCharToIdxs[currTargetChar][0]
            #     resp += 1
        
        return(resp)
            
            
```