"""Four conditions on one circuit: exact, finite-shot, noisy, perturbed."""
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError
from qml_lab import classify, prob_one

THETA, X, EPS, TRIALS = 0.222, 1.40, 0.10, 200

def circuit(x):
    qc = QuantumCircuit(1, 1)
    qc.ry(x, 0)
    qc.ry(THETA, 0)
    qc.measure(0, 0)
    return qc

# Asymmetric readout: a true 1 is misread more often than a true 0.
noise = NoiseModel()
noise.add_all_qubit_readout_error(ReadoutError([[0.98, 0.02], [0.10, 0.90]]))
backends = {"ideal": AerSimulator(), "noisy": AerSimulator(noise_model=noise)}

def class1_runs(backend, x, shots):
    jobs = backends[backend].run([circuit(x)] * TRIALS, shots=shots,
                                 seed_simulator=7, optimization_level=0)
    counts = [jobs.result().get_counts(i) for i in range(TRIALS)]
    return sum(2 * c.get("1", 0) >= shots for c in counts)

print(f"exact p1={prob_one(X, THETA):.4f} class={classify(X, THETA)}; "
      f"perturbed p1={prob_one(X-EPS, THETA):.4f} class={classify(X-EPS, THETA)}")
print("condition               shots  runs predicting class 1")
for name, backend, x in (("ideal", "ideal", X), ("noisy", "noisy", X),
                         ("ideal + perturbation", "ideal", X - EPS),
                         ("noisy + perturbation", "noisy", X - EPS)):
    for shots in (100, 1000, 10000):
        print(f"{name:<22} {shots:>6}  {class1_runs(backend, x, shots)}/{TRIALS}")
