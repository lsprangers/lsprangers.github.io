---
title: resultingStringAfterAdjacentRemovals
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# resultingStringAfterAdjacentRemovals

```python
class Solution:
    def resultingString(self, s: str) -> str:
        resp = []
        idx = 0
        while idx < len(s):
            resp.append(s[idx])
            idx += 1
            
            while len(resp) > 1 and \
                (
                    abs(ord(resp[-1]) - ord(resp[-2])) == 1 or \
                    26 - abs(ord(resp[-1]) - ord(resp[-2])) == 1
                ):
                resp.pop()
                resp.pop()
        
        return("".join(resp))

```