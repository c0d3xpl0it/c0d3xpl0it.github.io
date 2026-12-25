"""Compare an empirical attack with a state-distance certificate."""
import math
from qml_lab import EPS, N, classify, label, prob_one

THETA = 0.222                      # parameter trained by qml_lab.py
test = [0.2 + 2.3 * (i + 0.75) / N for i in range(N)]

# RY-encoded pure states: trace distance = |sin((x' - x) / 2)|.
radius = math.sin(EPS / 2)
attacked = certified = 0
for x in test:
    y = classify(x, THETA)
    attacked += any(classify(x + d, THETA) != y for d in (-EPS, EPS))
    # No measurement can move a probability by more than the trace distance.
    certified += abs(prob_one(x, THETA) - 0.5) > radius

print(f"state radius (trace distance)  {radius:.5f}")
print(f"decision changed by the attack {attacked}/{N}")
print(f"decision certified stable      {certified}/{N}")
print(f"undecided                      {N - attacked - certified}/{N}")
