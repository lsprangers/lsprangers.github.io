---
title: maxConsecutiveOnes
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# maxConsecutiveOnes

```python
class Solution:
    def findMaxConsecutiveOnes(self, nums: list[int]) -> int:
        n = len(nums)
        resp = 0
        left = 0
        while left < n:
            if nums[left] == 0:
                left += 1
                continue
            
            right = left
            while right < n:
                if nums[right] == 1:
                    right += 1
                else:
                    break
            
            resp = max(resp, right - left)
            left = right
        
        return(resp)
```