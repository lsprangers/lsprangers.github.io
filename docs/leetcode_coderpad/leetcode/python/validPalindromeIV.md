---
title: validPalindromeIV
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# validPalindromeIV

```python
class Solution:
    def makePalindrome(self, s: str) -> bool:
        left = 0
        right = len(s) - 1
        nOps = 0
        while left <= right and nOps < 3:
            if s[left] != s[right]:
                nOps += 1
            left += 1
            right -= 1
        
        return(nOps < 3)
```