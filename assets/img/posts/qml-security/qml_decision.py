"""Change only the decision threshold; leave the model untouched."""
from qml_lab import N, label, prob_one

THETA = 0.222                      # parameter trained by qml_lab.py
test = [0.2 + 2.3 * (i + 0.75) / N for i in range(N)]
class1 = [x for x in test if label(x) == 1]

print("threshold  accuracy  class 1 missed")
for threshold in (0.50, 0.55, 0.60, 0.70):
    pred = {x: int(prob_one(x, THETA) >= threshold) for x in test}
    accuracy = sum(pred[x] == label(x) for x in test) / N
    missed = sum(pred[x] == 0 for x in class1)
    print(f"{threshold:>9.2f}  {accuracy:>8.2%}  {missed}/{len(class1)}")
