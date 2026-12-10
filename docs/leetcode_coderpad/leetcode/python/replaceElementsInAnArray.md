---
title: replaceElementsInAnArray
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# replaceElementsInAnArray

```python
class Solution:
    def arrayChange(self, nums: list[int], operations: list[list[int]]) -> list[int]:
        numToIdx = defaultdict(int)
        for idx, num in enumerate(nums):
            numToIdx[num] = idx
        
        for numToFind, numToInsert in operations:
            numToFindIdx = numToIdx[numToFind]
            nums[numToFindIdx] = numToInsert
            del numToIdx[numToFind]
            numToIdx[numToInsert] = numToFindIdx
        
        return(nums)
```