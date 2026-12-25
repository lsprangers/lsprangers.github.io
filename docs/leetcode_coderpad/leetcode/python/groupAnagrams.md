---
title: groupAnagrams
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# groupAnagrams

```python
class Solution:
    def groupAnagrams(self, strs: list[str]) -> list[list[str]]:
        freqsToIdx = defaultdict(list)
        for _str in strs:
            freqs = [0] * 26
            for c in _str:
                k = ord('a') - ord(c)
                freqs[k] += 1
            freqsToIdx[tuple(freqs)].append(_str)
        
        resp = []
        for k, v in freqsToIdx.items():
            resp.append(v)
        
        return(resp)
```