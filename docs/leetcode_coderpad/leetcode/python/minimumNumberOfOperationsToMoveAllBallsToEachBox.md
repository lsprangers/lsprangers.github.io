---
title: minimumNumberOfOperationsToMoveAllBallsToEachBox
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# minimumNumberOfOperationsToMoveAllBallsToEachBox

```python
class Solution:
    def minOperations(self, boxes: str) -> list[int]:
        self.n = len(boxes)
        self.resp = []
        
        # number of operations to move all balls to each of the i boxes
        # O(n^2)
        for idx in range(self.n):
            # number of balls in a box can be > 1
            thisResp = 0
            for boxIdx in range(self.n):
                # count 1 if there's a 1, else 0
                thisResp += abs(idx - boxIdx) * int(boxes[boxIdx])
            
            self.resp.append(thisResp)

        return(self.resp)
```