---
title: numberOfDistinctIntegersAfterReversingOperations
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# numberOfDistinctIntegersAfterReversingOperations

```python
class Solution:
    def countDistinctIntegers(self, nums: list[int]) -> int:
        seen = set(nums)
        for n in nums:
            seen.add(self.revDigit(n))
        
        return(len(seen))
    
    def revDigit(self, num: int) -> int:
        # 102
        p = 1 if num == 0 else math.floor(math.log10(abs(num)))
        resp = 0
        while num > 0:
            currDigit = num % 10
            num //= 10
            resp += currDigit * (10 ** p)
            p -= 1

        return(resp)
```