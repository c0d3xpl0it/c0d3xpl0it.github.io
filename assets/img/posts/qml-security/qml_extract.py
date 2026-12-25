"""Label-only extraction of the local one-qubit classifier."""
import math
import random
from qml_lab import N, classify, prob_one

THETA = 0.222                      # secret held by the "service"
heldout = [0.2 + 2.3 * (i + 0.5) / N for i in range(N)]

def service(x, shots, rng):
    """Return only a class label, as a prediction API would."""
    if shots is None:
        return classify(x, THETA)
    ones = sum(rng.random() < prob_one(x, THETA) for _ in range(shots))
    return int(2 * ones >= shots)

def extract(budget, shots, rng):
    low, high = 0.2, 2.5           # documented input range
    for _ in range(budget):
        mid = (low + high) / 2
        if service(mid, shots, rng):
            high = mid
        else:
            low = mid
    return (low + high) / 2

def agreement(boundary):
    return sum(int(x >= boundary) == classify(x, THETA) for x in heldout) / N

print("queries  shots  mean agreement  worst agreement  (200 runs)")
for shots in (None, 1000, 100):
    for budget in (4, 8, 12):
        rng = random.Random(11)
        runs = [agreement(extract(budget, shots, rng))
                for _ in range(1 if shots is None else 200)]
        print(f"{budget:>7}  {str(shots or 'exact'):>5}  {sum(runs)/len(runs):>14.2%}  "
              f"{min(runs):>15.2%}")
