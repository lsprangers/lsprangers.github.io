---
title: minimumDominoRotationsForEqualRow
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# minimumDominoRotationsForEqualRow

```python
class Solution:
    def minDominoRotations(self, tops: list[int], bottoms: list[int]) -> int:
        topToSet = defaultdict(set)
        bottomToSet = defaultdict(set)
        for idx, num in enumerate(tops):
            topToSet[num].add(idx)
        for idx, num in enumerate(bottoms):
            bottomToSet[num].add(idx)
        
        
        resp = float("inf")
        n = len(tops)
        for num in range(1,7):

            # don't have an ability to reach all 6
            idxs = topToSet[num].union(bottomToSet[num])
            if len(idxs) < n:
                continue
            
            nSwapsNeeded = min(
                n - len(topToSet[num]), 
                n - len(bottomToSet[num])
            )
            resp = min(resp, nSwapsNeeded)
        
        return(resp if resp != float("inf") else -1)
```