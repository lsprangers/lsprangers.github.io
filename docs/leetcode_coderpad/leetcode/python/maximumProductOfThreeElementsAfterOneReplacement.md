---
title: maximumProductOfThreeElementsAfterOneReplacement
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# maximumProductOfThreeElementsAfterOneReplacement

```python
class Solution:
    def maxProduct(self, nums: List[int]) -> int:
        # we can only choose 3 nums, which means we need to find the max 2 regardless
        #   of sign. We can change the last sign to whatever
        nums = [abs(n) for n in nums]
        nums.sort()
        return(
            nums[-1] * nums[-2] * 10**5
        )
```