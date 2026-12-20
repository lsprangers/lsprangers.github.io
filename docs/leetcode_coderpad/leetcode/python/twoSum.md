---
title: twoSum
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# twoSum

```python
class Solution:
    def twoSum(self, nums: list[int], target: int) -> list[int]:
        numToIdx = {}
        for idx, n in enumerate(nums):
            need = target - n
            if need in numToIdx:
                return([numToIdx[need], idx])
            
            numToIdx[n] = idx
        
        return([])
```