---
title: sortItemsByGroupRespectingDependencies
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# sortItemsByGroupRespectingDependencies

```python
class Solution:
    def sortItems(self, n: int, m: int, group: list[int], beforeItems: list[list[int]]) -> list[int]:
        groupNodeToDep = defaultdict(set)
        groupDepToNode = defaultdict(set)
        itemNodeToDep = defaultdict(set)
        itemDepToNode = defaultdict(set)
        itemToGroup = defaultdict(int)
        groupToItems = defaultdict(set)


        nextGroup = max(group) + 1

        for idx in range(n):
            item = idx
            if group[item] == -1:
                group[item] = nextGroup
                nextGroup += 1
            
            itemGroup = group[item]
            itemToGroup[item] = itemGroup
            groupToItems[itemGroup].add(item)

            

            for itemDep in beforeItems[item]:
                itemNodeToDep[item].add(itemDep)
                itemDepToNode[itemDep].add(item)
        
        for idx in range(n):
            item = idx       
            itemGroup = group[item]

            groupNodeToDep.setdefault(itemGroup, set())

            for itemDep in itemNodeToDep[item]:
                itemDepGroup = itemToGroup[itemDep]
                if itemDepGroup != itemGroup:
                    groupNodeToDep[itemGroup].add(itemDepGroup)
                    groupDepToNode[itemDepGroup].add(itemGroup)
        
        
        groupDag = self.topoSort(groupNodeToDep, groupDepToNode)
        if len(groupDag) != len(groupNodeToDep):
            return []

        itemDag = self.topoSort(itemNodeToDep, itemDepToNode)
        if len(itemDag) != n:
            return []

        orderedItemsByGroup = defaultdict(list)
        for item in itemDag:
            itemGroup = itemToGroup[item]
            orderedItemsByGroup[itemGroup].append(item)

        # loop over groups, then for each group get the items
        return [item for groupId in groupDag for item in orderedItemsByGroup[groupId]]
    
    def topoSort(self, nodeToDep: Dict[int, set], depToNode: Dict[int, set]) -> list[int]:
        dq = deque([])
        resp = []
        for node, deps in nodeToDep.items():
            if len(deps) == 0:
                dq.append(node)
        
        while dq:
            currNode = dq.popleft()
            resp.append(currNode)

            for upstreamNode in depToNode[currNode]:
                nodeToDep[upstreamNode].remove(currNode)
                if len(nodeToDep[upstreamNode]) == 0:
                    dq.append(upstreamNode)
            
        return(resp)
```