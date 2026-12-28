---
title: minimumLightsToIlluminateARoad
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# minimumLightsToIlluminateARoad

```python
class Solution:
    def minLights(self, lights: list[int]) -> int:
        n = len(lights)
        illuminated = [0] * n
        currIdx = 0
        # l2r
        while currIdx < n:
            lightAmount = lights[currIdx]
            if lightAmount == 0:
                currIdx += 1
            else:
                rightIdx = min(n, currIdx + lights[currIdx] + 1)

                while currIdx < rightIdx:
                    illuminated[currIdx] = 1
                    rightIdx = min(
                        n,
                        max(rightIdx, currIdx + lights[currIdx] + 1) 
                    )
                    currIdx += 1

        # r2l
        currIdx = n - 1
        while currIdx > -1:
            lightAmount = lights[currIdx]
            if lightAmount == 0:
                currIdx -= 1
            else:
                leftIdx = max(-1, currIdx - lights[currIdx] - 1)

                while currIdx > leftIdx:
                    illuminated[currIdx] = 1
                    leftIdx = max(
                        -1,
                        min(leftIdx, currIdx - lights[currIdx] - 1)
                    )
                    currIdx -= 1

        resp = 0
        for idx, lightAmount in enumerate(lights):
            # at this point lightAmount = 0
            if illuminated[idx] == 1:
                continue

            # here we need to find a placement for it
            left = max(0, idx - 1)
            right = min(n - 1, idx + 1)
            if lights[right] == 0:
                lights[right] = 1
                illuminated[right] = 1
                illuminated[idx] = 1
                if right < n - 1:
                    illuminated[right + 1] = 1
            elif lights[idx] == 0:
                lights[idx] = 1
                illuminated[left] = 1
                illuminated[idx] = 1   

            resp += 1

        return(resp)               

```