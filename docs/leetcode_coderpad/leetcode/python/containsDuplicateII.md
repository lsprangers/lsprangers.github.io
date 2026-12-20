---
title: containsDuplicateII
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# containsDuplicateII

```python
class Solution:
    def containsNearbyDuplicate(self, nums: list[int], k: int) -> bool:
        minHeap = []
        for idx, n in enumerate(nums):
            heapq.heappush(minHeap, (n, idx))
        
        while minHeap:
            currNum, currIdx = heapq.heappop(minHeap)
            while minHeap and minHeap[0][0] == currNum:
                if abs(minHeap[0][1] - currIdx) <= k:
                    return(True)
                currNum, currIdx = heapq.heappop(minHeap)
        
        return(False)
```