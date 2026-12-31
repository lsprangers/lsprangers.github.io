---
title: setMismatch
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# setMismatch

```python
class Solution:
    def findErrorNums(self, nums: list[int]) -> list[int]:
        # [1, 2, 3, 4] = (n * (n+1)) // 2 = 10
        # [1, 2, 2, 4] = 9  (-1)
        # [1, 3, 3, 4] = 11 (+1)
        # [1, 1, 2, 3] = 7  (-3)

        # 1 2 3 4 = S
        # 1 2 2 4 = S - 1 (dupe is 2, 2 + 1 is missing)
        # 1 1 2 3 = S - 3 (dupe is 1, 1 + 3 is missing)
        # 1 2 4 4 = S + 1 (dupe is 4, 4 - 1 is missing)

        # if the new array is sorted we can do this in O(1)
        #   but if it's not we have to track what one is a dupe, 
        #   which means we should just track frequencies since both require
        #   O(n) space
        # If it's not sorted, we could also just sort it

        # spoiler...they're not sorted
        nums.sort()
        n = len(nums)
        realSum = (n * (n + 1)) // 2
        currSum = 0
        dupe = None
        for idx, num in enumerate(nums):
            currSum += num
            if idx == 0:
                continue
            
            if nums[idx] == nums[idx - 1]:
                dupe = num
        
        diff = realSum - currSum
        missing = dupe + diff
        return([dupe, missing])
```

Now let's just do it the easy way
```python
class Solution:
    def findErrorNums(self, nums: list[int]) -> list[int]:
        # [1, 2, 3, 4] = (n * (n+1)) // 2 = 10
        # [1, 2, 2, 4] = 9  (-1)
        # [1, 3, 3, 4] = 11 (+1)
        # [1, 1, 2, 3] = 7  (-3)

        # 1 2 3 4 = S
        # 1 2 2 4 = S - 1 (dupe is 2, 2 + 1 is missing)
        # 1 1 2 3 = S - 3 (dupe is 1, 1 + 3 is missing)
        # 1 2 4 4 = S + 1 (dupe is 4, 4 - 1 is missing)

        # if the new array is sorted we can do this in O(1)
        #   but if it's not we have to track what one is a dupe, 
        #   which means we should just track frequencies since both require
        #   O(n) space
        # If it's not sorted, we could also just sort it
        #   Spoiler: It's not sorted!

        freqs = collections.Counter(nums)
        n = len(nums)
        realSum = (n * (n+1)) // 2
        currSum = sum(nums)
        dupe = None
        for k, v in freqs.items():
            if v == 2:
                dupe = k
                break
        
        diff = realSum - currSum
        missing = dupe + diff
        return([dupe, missing])
```