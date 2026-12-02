---
title: uniqueNumberOfOccurrences
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# uniqueNumberOfOccurrences

```python
class Solution:
    def uniqueOccurrences(self, arr: List[int]) -> bool:
        freqs = collections.Counter(arr)
        seen = set()
        for k, v in freqs.items():
            if v in seen:
                return(False)
            seen.add(v)
        
        return(True)
```