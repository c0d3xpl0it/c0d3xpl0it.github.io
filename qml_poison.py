"""Same number of flipped labels, two ways of choosing them."""
import math
import random
from qml_lab import N, classify, label, prob_one

train = [0.2 + 2.3 * (i + 0.25) / N for i in range(N)]
test = [0.2 + 2.3 * (i + 0.75) / N for i in range(N)]
grid = [i / 1000 for i in range(-500, 501)]

def fit(labels):
    def loss(t):
        total = 0.0
        for x, y in zip(train, labels):
            p = min(1 - 1e-12, max(1e-12, prob_one(x, t)))
            total -= math.log(p if y else 1 - p)
        return total
    return min(grid, key=loss)

def accuracy(theta):
    return sum(classify(x, theta) == label(x) for x in test) / N

def flip(chosen):
    return [1 - label(x) if i in chosen else label(x)
            for i, x in enumerate(train)]

print(f"clean                theta={fit(flip(set())):+.3f} "
      f"accuracy={accuracy(fit(flip(set()))):.2%}")
ones = [i for i, x in enumerate(train) if label(x) == 1]
for rate in (0.05, 0.10):
    k = int(rate * N)
    runs = []
    for seed in range(10):
        chosen = set(random.Random(seed).sample(range(N), k))
        runs.append(accuracy(fit(flip(chosen))))
    print(f"random   {rate:.0%} labels  accuracy mean={sum(runs)/10:.2%} "
          f"min={min(runs):.2%} (10 seeds)")
    # Targeted: class-1 records whose encoded states lie furthest from class 0.
    chosen = set(sorted(ones, key=lambda i: -train[i])[:k])
    theta = fit(flip(chosen))
    print(f"targeted {rate:.0%} labels  theta={theta:+.3f} "
          f"accuracy={accuracy(theta):.2%}")
