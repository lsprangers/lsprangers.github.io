---
title: minimumAverageDifference
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# minimumAverageDifference

```python
class Solution:
    def minimumAverageDifference(self, nums: list[int]) -> int:
        rightSum = sum(nums)
        totalCount = len(nums)
        leftSum = 0
        minTotal = float("inf")
        resp = None
        
        for leftIdx in range(totalCount):
            leftCount = leftIdx + 1
            leftSum += nums[leftIdx]
            rightSum -= nums[leftIdx]
            rightCount = totalCount - leftCount
            leftAvg = None
            if leftCount == 0:
                leftAvg = 0
            else:
                leftAvg = (leftSum // leftCount)

            rightAvg = None
            if rightCount == 0:
                rightAvg = 0
            else:
                rightAvg = (rightSum // rightCount)

            diff = abs(leftAvg - rightAvg)
            if diff < minTotal:
                minTotal = diff
                resp = leftIdx
        
        return(resp)
```