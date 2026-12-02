---
title: applyDiscountEveryNOrders
category: Leetcode Solutions
difficulty: Advanced
show_back_link: true
---

# applyDiscountEveryNOrders

```python
class Cashier:

    def __init__(self, n: int, discount: int, products: list[int], prices: list[int]):
        self.n = n                      # every nth customer
        self.discount = discount        # apply this discount. bill * ((100 - discount) / 100)
        self.products = products        # ith product ID
        self.prices = prices            # ith product cost
        self.customerCount = 1          # current customer
        self.productToPrice = {}
        for idx in range(len(self.products)):
            self.productToPrice[self.products[idx]] = self.prices[idx]

    def getBill(self, product: list[int], amount: list[int]) -> float:
        discount = 0
        if self.customerCount % self.n == 0:
            discount = self.discount

        subtotal = 0
        for thisAmount, thisProduct in zip(amount, product):
            subtotal += (self.productToPrice[thisProduct] * thisAmount)
        
        subtotal *= ((100 - discount) / 100)
        self.customerCount += 1
        return(subtotal)

# Your Cashier object will be instantiated and called as such:
# obj = Cashier(n, discount, products, prices)
# param_1 = obj.getBill(product,amount)
```