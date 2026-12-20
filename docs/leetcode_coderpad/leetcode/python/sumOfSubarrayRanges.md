---
title: sumOfSubarrayRanges
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# sumOfSubarrayRanges

```python
class Solution:
    def subArrayRanges(self, nums: list[int]) -> int:
        resp = 0
        n = len(nums)
        for left in range(n):
            currMax = nums[left]
            currMin = nums[left]
            for right in range(left + 1, n):
                currMax = max(currMax, nums[right])
                currMin = min(currMin, nums[right])
                resp += currMax - currMin
        
        return(resp)
```