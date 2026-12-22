---
title: minimumDeletionsForAtMostKDistinctCharacters
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# minimumDeletionsForAtMostKDistinctCharacters

```python
class Solution:
    def minDeletion(self, s: str, k: int) -> int:
        freqs = collections.Counter(s)

        minHeap = []
        for c, freq in freqs.items():
            heapq.heappush(minHeap, (freq, c))
        
        resp = 0
        while minHeap and len(minHeap) > k:
            resp += minHeap[0][0]
            heapq.heappop(minHeap)
        
        return(resp)
```