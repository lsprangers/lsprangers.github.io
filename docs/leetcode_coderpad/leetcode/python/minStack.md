---
title: minStack
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# minStack

Cheating with a heap
```python
class MinStack:

    def __init__(self):
        self.minHeap = []
        self.stack = []

    def push(self, value: int) -> None:
        self.stack.append(value)
        heapq.heappush(self.minHeap, value)
        return
        
    def pop(self) -> None:
        curr = self.stack.pop()
        self.minHeap.remove(curr)
        heapq.heapify(self.minHeap)
        return

    def top(self) -> int:
        return(self.stack[-1])

    def getMin(self) -> int:
        return(self.minHeap[0])
        


# Your MinStack object will be instantiated and called as such:
# obj = MinStack()
# obj.push(value)
# obj.pop()
# param_3 = obj.top()
# param_4 = obj.getMin()
```


```python
# [3, 4, 2, 6, 1] --> stack
# [3, 3, 2, 2, 1] --> minStack
# Have to pop off both at the same time


class MinStack:

    def __init__(self):
        self.stack = []
        self.minStack = []
        

    def push(self, value: int) -> None:
        if len(self.stack) == 0:
            self.stack.append(value)
            self.minStack.append(value)
            return
        
        self.minStack.append(
            min(self.minStack[-1], value)
        )
        self.stack.append(value)
        return
        

    def pop(self) -> None:
        self.minStack.pop()
        return(
            self.stack.pop()
        )
        

    def top(self) -> int:
        return(self.stack[-1])

    def getMin(self) -> int:
        return(self.minStack[-1])  
        


# Your MinStack object will be instantiated and called as such:
# obj = MinStack()
# obj.push(value)
# obj.pop()
# param_3 = obj.top()
# param_4 = obj.getMin()
```