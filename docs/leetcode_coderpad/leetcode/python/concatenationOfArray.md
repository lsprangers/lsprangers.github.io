---
title: concatenationOfArray
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# concatenationOfArray

```python
class Solution:
    def getConcatenation(self, nums: list[int]) -> list[int]:
        n = len(nums)
        resp = [None] * (2*n)
        for idx in range(n):
            resp[idx] = nums[idx]
            resp[idx + n] = nums[idx]
        
        return(resp)
```