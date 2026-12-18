"""Proof of concept: a one-layer Fourier neural operator (FNO) misses a heat alarm.

Toy, fully synthetic setup. Nothing here touches a real system.
Physics: 1D heat equation on a ring, solved exactly in Fourier space.
A Fourier mode with k crests keeps a fraction exp(-0.008 * k**2) of its height.

Usage:
    python fno_missed_alarm_poc.py            # model seed 12
    python fno_missed_alarm_poc.py --seed 13  # second run, different seed

Requires Python 3.9+ and NumPy.
"""
import argparse

import numpy as np

N, WIDTH, DECAY, LIMIT = 128, 8, 0.008, 1.63
x = 2 * np.pi * (np.arange(N) / N - 0.5)
fft, ifft = np.fft.rfft, np.fft.irfft
k = np.arange(N // 2 + 1)

# 256 smooth training maps (frequencies 0 to 16) and their exact answers.
# The training data use a fixed seed (42); --seed changes only the model's
# initialisation and minibatch order.
rng = np.random.default_rng(42)
A = fft(rng.normal(size=(256, N)))
A[:, k > 16] = 0
A[:, 0] = N * rng.uniform(-1.5, 1.5, len(A))
U, Y = ifft(A, n=N), ifft(A * np.exp(-DECAY * k**2), n=N)


def features(u, cutoff):
    """Pointwise branch plus one channel per Fourier mode up to the cutoff."""
    s = fft(u)
    return np.stack([u] + [ifft(s * (k == j), n=N) for j in range(cutoff + 1)], axis=-1)


def fit(cutoff, seed):
    """Train a one-layer FNO (ReLU, Adam, 800 steps)."""
    f, r = features(U, cutoff), np.random.default_rng(seed)
    w = r.normal(0, 0.3, size=(cutoff + 3, WIDTH))
    m, v = np.zeros_like(w), np.zeros_like(w)
    for i in range(1, 801):
        ids = r.integers(0, len(U), 16)
        z = f[ids].reshape(-1, cutoff + 2)
        h = np.maximum(0, z @ w[:-1])
        e = (h @ w[-1] - Y[ids].ravel()) / len(z)
        g = np.vstack((z.T @ ((e[:, None] * w[-1]) * (h > 0)), e @ h))
        m, v = 0.9 * m + 0.1 * g, 0.999 * v + 0.001 * g**2
        w -= 0.015 * (m / (1 - 0.9**i)) / (np.sqrt(v / (1 - 0.999**i)) + 1e-8)
    return w


def test(w, crests):
    """Broad warm side plus a 0.10 ripple with the given number of crests."""
    u = 1 + 0.60 * np.cos(x)
    y = 1 + 0.60 * np.exp(-DECAY) * np.cos(x)
    if crests:
        ripple = 0.10 * np.cos(crests * x)
        u = u + ripple
        y = y + np.exp(-DECAY * crests**2) * ripple
    return y, np.maximum(0, features(u, len(w) - 3) @ w[:-1]) @ w[-1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=12)
    seed = parser.parse_args().seed
    print(f"model seed {seed}, alarm threshold {LIMIT}")
    for cutoff in (8, 12):
        w = fit(cutoff, seed)
        missed = []
        print(f"\ncutoff {cutoff}: crests  exact   model   outcome")
        for crests in range(17):
            y, p = test(w, crests)
            if p.max() < LIMIT <= y.max():
                outcome = "MISSED"
                missed.append(crests)
            elif y.max() < LIMIT <= p.max():
                outcome = "false alarm"
            else:
                outcome = "correct"
            print(f"          {crests:6}  {y.max():.4f}  {p.max():.4f}  {outcome}")
        print(f"cutoff {cutoff}: missed alarms at {missed or 'none'}")
    w = fit(8, seed)
    y, p = test(w, 9)
    print(f"\n9 crests, cutoff 8: relative L2 field error "
          f"{np.linalg.norm(y - p) / np.linalg.norm(y):.2%}")


if __name__ == "__main__":
    main()
