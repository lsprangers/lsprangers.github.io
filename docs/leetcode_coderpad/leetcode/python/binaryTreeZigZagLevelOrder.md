---
title: binaryTreeZigZagLevelOrder
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# binaryTreeZigZagLevelOrder

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def zigzagLevelOrder(self, root: TreeNode | None) -> list[list[int]]:
        if not root:
            return([])
        
        resp = []
        left = True
        dq = deque([root])
        while dq:
            levelSize = len(dq)
            thisLevel = []
            for _ in range(levelSize):
                currNode = dq.popleft()
                thisLevel.append(currNode.val)
                if currNode.left:
                    dq.append(currNode.left)
                if currNode.right:
                    dq.append(currNode.right)
            
            if left:
                resp.append(thisLevel)
            else:
                resp.append(thisLevel[::-1])
            
            left = not left
        
        return(resp)
```