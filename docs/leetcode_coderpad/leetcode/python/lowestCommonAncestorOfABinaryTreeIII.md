---
title: lowestCommonAncestorOfABinaryTreeIII
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# lowestCommonAncestorOfABinaryTreeIII

```python
"""
# Definition for a Node.
class Node:
    def __init__(self, val):
        self.val = val
        self.left = None
        self.right = None
        self.parent = None
"""

class Solution:
    def lowestCommonAncestor(self, p: 'Node', q: 'Node') -> 'Node':
        seen = set()
        stack = [p, q]
        while stack:
            currNode = stack.pop()
            if currNode.val in seen:
                return(currNode)
            seen.add(currNode.val)
            if currNode.parent:
                stack.append(currNode.parent)
        
        return(None)
```