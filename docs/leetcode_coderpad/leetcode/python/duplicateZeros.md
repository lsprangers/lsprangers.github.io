---
title: duplicateZeros
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# duplicateZeros

```python
class Solution:
    def duplicateZeros(self, arr: list[int]) -> None:
        """
        Do not return anything, modify arr in-place instead.
        """
        currIdx = 0
        n = len(arr)
        while currIdx < n:
            if arr[currIdx] == 0:
                arr.insert(currIdx, 0)
                currIdx += 1
                arr.pop()
            currIdx += 1
        
        return
        
```