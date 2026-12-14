---
title: deleteAndEarn
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# deleteAndEarn

```python
class Solution:
    def deleteAndEarn(self, nums: list[int]) -> int:
        # [4, 3, 3, 3, 2]
        #   Greedy doesn't work. We'd be deleting 3's
        # Even if we bundled things up like
        # [(4,4),(3,9),(2,2)]
        #   There'd be no good way to identify that we should
        #   Keep 3's. The entire thing is dependent on downstream numbers

        # This can be viewed as subproblems though. For any integer we can either 
        #   take it or leave it. The corresponding sub-problems overlap
        # [2,2,3,3,3,4]
        # Taking the first 2 results in
        #   [2,4] which is the same subproblem as taking the second 2 instead.
        # Leaving the first 2 results in 
        #   [2,3,3,3,4]...yada yada

        # The hint says to split the problem into take or don't take. You want to find the maximum
        #   of the subsets of both
        kv = defaultdict(int)
        maxK = 0
        for num in nums:
            kv[num] += num
            maxK = max(maxK, num)
        
        @cache
        def dp(n):
            if n < 2:
                return(kv[n])
            
            return(
                max(
                    dp(n-1), # don't take
                    kv[n] + dp(n-2) # take
                )
            )
        
        return(dp(maxK))
```