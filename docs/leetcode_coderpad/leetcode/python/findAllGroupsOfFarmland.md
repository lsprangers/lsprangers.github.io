---
title: findAllGroupsOfFarmland
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# findAllGroupsOfFarmland

```python
class Solution:
    def findFarmland(self, land: list[list[int]]) -> list[list[int]]:
        # 0 forest, 1 farm
        # group = rectangular area of hectares
        # no groups are adjacent - a 1 in a component isn't adjacent to any farmland
        #   in another group

        # Find all connected components. For each component find top left and bottom right
        # Therefore, do a sweep from left to right over each row to identify the top left
        #   and once you find a 1, just track the right most column and bottom most row. 
        #   Since the farmlands are rectangular, it's guaranteed the cross of these two
        #   are the bottom right
        resp = []
        self.nRows = len(land)
        self.nCols = len(land[0])
        self.seen = set()
        for row in range(self.nRows):
            for col in range(self.nCols):
                if (row, col) in self.seen or land[row][col] == 0:
                    continue
                
                topR, topC = row, col
                bottomR, bottomC = self.dfs(row, col, land)
                resp.append([topR, topC, bottomR, bottomC])
        
        return(resp)
    
    def isValid(self, row, col):
        return(
            -1 < row < self.nRows and
            -1 < col < self.nCols and
            (row, col) not in self.seen
        )
    
    def dfs(self, row, col, land):
        dirs = [
            [1,0],
            [0,1]
        ]
        stack = [(row, col)]
        maxRow, maxCol = row, col
        
        while stack:
            currRow, currCol = stack.pop()
            if (currRow, currCol) in self.seen:
                continue
            
            self.seen.add((currRow, currCol))
            maxRow, maxCol = max(maxRow, currRow), max(maxCol, currCol)
            
            for dx, dy in dirs:
                newRow = currRow + dx
                newCol = currCol + dy
                if self.isValid(newRow, newCol) and land[newRow][newCol] == 1:
                    stack.append((newRow, newCol))

        return(maxRow, maxCol)
```