---
title: smallerNumbersThanCurrent
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# smallerNumbersThanCurrent

```python
class Solution:
    def smallerNumbersThanCurrent(self, nums: list[int]) -> list[int]:
        # O(n^2) super easy
        
        # otherwise, we can do something with sorted list
        #   s = [1, 2, 2, 3, 8]
        #   bisect_left(s, 8) = 4

        sortedList = sorted(nums[:])
        resp = []
        for num in nums:
            resp.append(
                bisect_left(sortedList, num)
            )
        
        return(resp)
```

Supposed to do something with a frequency array and counting to get linear time complexity

```python
class Solution:
    def smallerNumbersThanCurrent(self, nums: list[int]) -> list[int]:
        freqs = [0] * 101
        for num in nums:
            freqs[num] += 1
        
        resp = []
        for num in nums:
            resp.append(
                sum(freqs[ : num])
            )
        
        return(resp)
```

And then optimize the above with a prefixSum to get O(1) lookup

```python
class Solution:
    def smallerNumbersThanCurrent(self, nums: list[int]) -> list[int]:
        freqs = [0] * 101
        for num in nums:
            freqs[num] += 1
        
        pfxSum = [0] * 101

        for i in range(1, 101):
            pfxSum[i] = pfxSum[i - 1] + freqs[i - 1]

        return [pfxSum[num] for num in nums]
```