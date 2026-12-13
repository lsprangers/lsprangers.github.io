---
title: replaceAllDigitsWithCharacters
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# replaceAllDigitsWithCharacters

```python
class Solution:
    def replaceDigits(self, s: str) -> str:
        def shift(c: str, x: int):
            return(
                chr(ord(c) + x)
            )
        
        resp = [c for c in s]
        for idx in range(1, len(s), 2):
            toReplace = shift(s[idx - 1], int(s[idx]))
            resp[idx] = str(toReplace)
        
        return("".join(resp))
```