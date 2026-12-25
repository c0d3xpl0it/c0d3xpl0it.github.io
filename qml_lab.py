"""Local pedagogical one-qubit classifier; no external services or data."""
import math
import random

PI = math.pi
THRESHOLD = 1.35
EPS = 0.10
N = 400

def prob_one(x, theta):
    # RY(x), then RY(theta), applied to |0>; Born rule.
    return math.sin((x + theta) / 2) ** 2

def classify(x, theta):
    return int(prob_one(x, theta) >= 0.5)

def label(x):
    return int(x >= THRESHOLD)

def loss(xs, theta):
    total = 0.0
    for x in xs:
        p = min(1-1e-12, max(1e-12, prob_one(x, theta)))
        total -= math.log(p if label(x) else 1-p)
    return total / len(xs)

def clip(x):
    return min(PI, max(0.0, x))

def report(name, xs, perturbed, theta):
    labels = [label(x) for x in xs]
    ok = [classify(x, theta) == y for x, y in zip(xs, labels)]
    after = [classify(x, theta) == y for x, y in zip(perturbed, labels)]
    clean = sum(ok)
    flips = sum(a and not b for a, b in zip(ok, after))
    robust = sum(a and b for a, b in zip(ok, after))
    assert max(abs(a-b) for a,b in zip(xs, perturbed)) <= EPS + 1e-12
    print(f"{name:<22} {clean:>3}/{len(xs)}    {flips:>3}     "
          f"{robust/len(xs):>7.2%}   {flips/clean:>7.2%}")

def measured_prob(x, theta, bit_flip=0.0):
    p = prob_one(x, theta)
    return bit_flip + (1 - 2 * bit_flip) * p

def sample_counts(p, shots, rng):
    return sum(rng.random() < p for _ in range(shots))

def main():
    # Disjoint deterministic synthetic train/test grids.
    train = [0.2 + 2.3*(i+0.25)/N for i in range(N)]
    test = [0.2 + 2.3*(i+0.75)/N for i in range(N)]
    candidates = [i / 1000 for i in range(-500, 501)]
    theta = min(candidates, key=lambda t: loss(train, t))
    print(f"theta={theta:.3f} radians; learned boundary={PI/2-theta:.6f}")
    print(f"training samples={len(train)}; held-out samples={len(test)}; eps={EPS}")
    print("test                   clean correct   flips  robust acc      ASR")
    report("clean", test, test, theta)
    rng = random.Random(42)
    random_delta = [clip(x + rng.choice([-EPS, EPS])) for x in test]
    report("random +/- eps", test, random_delta, theta)
    # White-box boundary stress; original latent label held fixed.
    directed = [clip(x + (EPS if label(x)==0 else -EPS)) for x in test]
    report("directed endpoints", test, directed, theta)
    # Choose one shared offset on the training split only.
    def train_flips(delta):
        return sum(classify(x, theta)==label(x) and
                   classify(clip(x+delta), theta)!=label(x) for x in train)
    shared = max([-EPS, EPS], key=train_flips)
    report(f"shared {shared:+.2f}", test, [clip(x+shared) for x in test], theta)
    # Inspect one held-out input close to the model's decision boundary.
    x = min((v for v in test if v < PI/2-theta), key=lambda v: PI/2-theta-v)
    print(f"\nNear-boundary input x={x:.6f}, true_class={label(x)}")
    rng = random.Random(7)
    for noise in (0.0, 0.05):
        p = measured_prob(x, theta, noise)
        for shots in (100, 1000):
            trials = [sample_counts(p, shots, rng) for _ in range(200)]
            ones = sum(c*2 >= shots for c in trials)
            print(f"bit_flip={noise:.2f}, shots={shots:4d}, p1={p:.5f}, "
                  f"class1_runs={ones}/200")
    # State fidelity and classification for one initially correct flip.
    pair = next((x, z) for x,z in zip(test, directed)
                if classify(x,theta)==label(x) and classify(z,theta)!=label(x))
    a,b = pair
    print(f"\nWitness x={a:.6f}, x'={b:.6f}, "
          f"true={label(a)}, predictions={classify(a,theta)}->{classify(b,theta)}, "
          f"fidelity={math.cos((b-a)/2)**2:.6f}")
    # Internal consistency checks.
    assert math.isclose(prob_one(0, 0), 0.0)
    assert math.isclose(prob_one(PI, 0), 1.0)
    assert label(a)==0 or label(a)==1
    assert len(set(train).intersection(test))==0

if __name__ == "__main__":
    main()
