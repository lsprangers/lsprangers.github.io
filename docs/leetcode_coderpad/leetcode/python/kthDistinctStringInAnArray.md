---
title: kthDistinctStringInAnArray
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# kthDistinctStringInAnArray

```python
class Solution:
    def kthDistinct(self, arr: list[str], k: int) -> str:
        freqs = collections.Counter(arr)
        currCount = 0
        for s in arr:
            if freqs[s] == 1:
                currCount += 1
            
            if currCount == k:
                return(s)
        
        return("")
```