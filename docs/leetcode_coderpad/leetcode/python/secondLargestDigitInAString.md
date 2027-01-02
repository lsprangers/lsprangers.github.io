---
title: secondLargestDigitInAString
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# secondLargestDigitInAString

```python
class Solution:
    def secondHighest(self, s: str) -> int:
        first = -1
        second = -1
        left = 0
        n = len(s)
        seen = set()
        while left < n:
            if s[left].isnumeric() and int(s[left]) not in seen:
                num = int(s[left])
                seen.add(num)

                if num > first:
                    second = first
                    first = num
                elif num > second:
                    second = num
            
            left += 1


        return(second)
```