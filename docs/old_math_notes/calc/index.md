---
title: Math Notes - Calculus
layout: default
---

# Calculus
Haha what a weird place to try and push all of these old notes

## Tangents
[Tangent Rates](https://tutorial.math.lamar.edu/Classes/CalcI/Tangents_Rates.aspx) are essentially ways to identify what is happening for a specific function $f$ at a specific point $a$ in terms of it's instantaneous rate of change, slope, etc

If $f(a)$ is a defined function like $2{a^2}$, we could plug in a specific value to it $a=1$ and get the output $(1, 2)$. If we wanted to find a tangent line to this, we could slowly take other values $Q = f(x)$ to find other values $(2, 4)$, etc

![Tangent, Secant, and Function](/img/tangent_secant_and_function.png)

To understand what the tangent to a function $f$ does at some point $f(a)$, you can start by finding the slope between some $P = f(a)$ and $Q = f(x)$, which will give you some sort of estimate of it. The slope is defined as
$$ f(a) - f(x) \over{x - a}$$

**As we scoot $x$ closer to $a$, the slope of the secant line should get closer to the slope of the tangent line**. Specifically, the slopes get closer.

Will then allow you to get some idea of change between two points on the line. The closer you move $x$ to $a$, i.e. $x \rarr a$, the closer $f(x)$ gets to $f(a)$, and you can eventually get an idea of the instantaneous rate of change for $f$ at some point $a$ if $x$ gets infinitely close to it

At the end of making $x$ close to $a$, the **tangent line becomes** $y = f(a) + m(x - a)$

If you then define the boundary around $x$ by some bubble, where both sides are defined by $h$, you get to something close to 
![H bubble around x](/img/tangent_h_bubble_around_x.png)

You can derive
$${{f(x) - f(a)} \over{x - a}} = {{f(a + h) - f(a)} \over{a + h - a}} = {{f(a + h) - f(a)} \over{h}}$$

## Limits
In the above tangent lines, we essentially chose a few $x$ that continuously got closer to $a$ to help us understand how some function behaves at $a$

As $x$ got infinitely close to $a$, we were able to see the difference between $f(x) - f(a)$. If we hypothetically couldn't see what was exactly happening at $f(a)$, we could continuously make $x$ closer to $a$, and follow the trend of $f(x)$, which would indicate to us what $f(a)$ probably results in. This eventually creates the notion of a **Limit**:
$$\lim_{x \to a} f(x) = L$$

We can say the limit of $f(x)$ **is** $L$ as $x$ approaches $a$ provided we can make $f(x)$ as close to $L$ as we want for all $x$ sufficiently close to $a$, from both sides, without actually letting $x$ be $a$.

Eventually [real analysis will define this as](https://tutorial.math.lamar.edu/Classes/CalcI/DefnOfLimit.aspx):
$$ \forall \epsilon \gt 0 \text{ } \exists \text{ } \delta \gt 0 : 0 \lt |f(x)-L| \lt \epsilon \text{ whenever } 0 \lt |x-a| \lt \delta$$

This way of defining a limit is basically saying that output of $f$ is infinitely close to $L$ whenever we place $x$ infinitely close to $a$. The reason it says "there exists some $\delta$" is that the delta 

![Epsilon Delta Limit](/img/epsilon_delta_limit.png)

What the definition is telling us is that for any number $\epsilon \gt 0$ that we pick we can go to our graph and sketch two horizontal lines at $L + \epsilon$ and $L - \epsilon$ as shown on the graph above. Then somewhere out there in the world is another number $\delta \gt 0$, which we will need to determine, that will allow us to add in two vertical lines to our graph at $a + \delta$ and $a - \delta$

If we take any $x$ in the pink region, i.e. between $a + \delta$ and $a - \delta$ , then this $x$ will be closer to $a$ than either of $a + \delta$ and $a - \delta$. Or, $|x - a| \lt \delta$

If we now identify the point on the graph that our choice of $x$ gives, then this point on the graph will lie in the intersection of the pink and yellow region. This means that this function value $f(x)$ will be closer to $L$ than either of $L + \epsilon$ and $L - \epsilon$

The main idea is that for most continuous "nice" functions, there's infinite delta's we could choose that suffice, but this definition allows us to find specific $\delta$ that make the above equation work. I.e if we want our $|f(x) - L| \lt 0.00001$, or some specific $\epsilon$, there exists some $x$ out there, call it $X$, which is sufficiently close enough to $a$, such that every other $\hat{X}$ as close or closer to $a$ will ensure it's $|f(\hat{X}) - L| \lt 0.00001$

### Limit Example
Prove
$$\lim_{x \to 0} x^2 = 0$$

How to show that $|x^2 - 0| \lt \epsilon \text{ whenever } |x - 0| \lt \delta$

We can just solve the left hand side and see 
$|x^2| \lt \epsilon \text{ whenever } |x| \lt \delta$

So if we just chose $\delta = \sqrt{\epsilon}$, both sides would eventually be true
$$|x^2| \lt \epsilon \text{ whenever } |x| \lt \sqrt{\epsilon}$$

Is fairly easy to prove, with some tweaking of what happens in the negative case. But altogether, we now found a $\delta$ we can express in terms of $\epsilon$, i.e. we can show there does exist some real number $\delta$ (which we know is real because $\epsilon$ is real) that is sufficient on the inequalities above. Therefore we can say the limit does in fact approach 0, and so that function will approach that value $L = 0$ as $x \rarr 0$