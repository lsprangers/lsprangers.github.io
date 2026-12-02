---
title: smallestStringWithSwaps
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# smallestStringWithSwaps

```python
class UnionFind:
    def __init__(self, n):
        self.rank = [1] * n
        self.root = [i for i in range(n)]
    
    def find(self, x):
        if self.root[x] != x:
            self.root[x] = self.find(self.root[x])
        
        return(self.root[x])
    
    def union(self, x, y):
        rootX = self.find(x)
        rootY = self.find(y)
        if rootX == rootY:
            return(False)
        
        if self.rank[rootX] < self.rank[rootY]:
            self.root[rootX] = rootY
        else:
            self.root[rootY] = rootX
        
        return(True)
    
    def isConnected(self, x, y):
        rootX = self.find(x)
        rootY = self.find(y)
        if rootX == rootY:
            return(True)   

        return(False)     

class Solution:
    def smallestStringWithSwaps(self, s: str, pairs: list[list[int]]) -> str:
        # s = "dcab", pairs = [[0,3],[1,2],[0,2]]
        # if we swap 0->3 0->2 it's OK
        # if we swap 0->2 there's no good way to swap 2->3

        # dcab
        # bcad or acdb
        # acbd - can't get acdb to this

        # zzzzzzazzzzzz
        # [0,1], [1,2],...., [0,6],....
        
        # for whatever nodes are connected, we know we can eventually create the smallest substring
        #   from all of those nodes. dcab
        #   [0,3], [1,2], [0,2] means our connected nodes are [d,b] (03), [c,a] (12), [d,b,c,a](031202)
        #   if we just have [0,3],[1,2] then we have 2 components [d,b], [c,a] which turns into 
        #       [b,d] and [a,c]. And then we connect them to get bacd. 
        #   we need to keep an index of what component to pull from in the string
        uf = UnionFind(len(s))
        for x, y in pairs:
            uf.union(x, y)
        
        componentChars = defaultdict(list)

        for sIdx in range(len(s)):
            _char = s[sIdx]
            parent = uf.find(sIdx)
            heapq.heappush(componentChars[parent], _char)

        resp = []
        for sIdx in range(len(s)):
            _char = s[sIdx]
            parent = uf.find(sIdx)
            resp.append(
                heapq.heappop(componentChars[parent])
            )
        
        return("".join(resp))


```