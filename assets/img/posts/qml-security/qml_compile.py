from math import pi
from mqt import qcec
from qiskit import QuantumCircuit, transpile

def model(theta, extra=0.0):
    qc = QuantumCircuit(2)
    qc.ry(1.10, 0)                 # encoder, fixed test input
    qc.ry(0.40, 1)
    qc.ry(theta, 0)                # trained layer
    qc.cx(0, 1)
    qc.ry(0.35 + extra, 1)
    return qc

approved = model(0.222)
compiled = transpile(approved, basis_gates=["rz", "sx", "x", "cx"],
                     optimization_level=3, seed_transpiler=7)
tampered = transpile(model(0.222, extra=0.05),
                     basis_gates=["rz", "sx", "x", "cx"],
                     optimization_level=3, seed_transpiler=7)

print("approved gates:", dict(approved.count_ops()))
print("compiled gates:", dict(compiled.count_ops()))
for name, candidate in (("compiled", compiled), ("tampered", tampered)):
    print(name, qcec.verify(approved, candidate).equivalence)
