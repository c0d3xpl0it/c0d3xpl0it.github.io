---
title: "When the Qubit Is the Attack Surface: A Primer on Red Teaming Quantum Machine Learning"
date: 2026-12-25 21:00:00 +0400
categories: [Security, AI Red Teaming]
tags: [quantum-ml, adversarial-ml, red-teaming, pentesting, qiskit, pennylane, quantum-security]
description: "How quantum machine learning models can be attacked through their inputs, training data, circuits, compilers and hardware, and how to red team and defend them. Includes labs that need no quantum computer."
math: true
image: /assets/img/posts/qml-security/banner.webp
image_alt: "Two near-identical cat photos pass through a golden quantum computer; a hidden red perturbation on the second tips its qubit, and the model answers dog instead of cat."
---

## In short

- Quantum machine learning (QML) places a quantum circuit inside an otherwise ordinary machine learning system. You do not need a quantum computer to attack one. Most of the attack surface is classical: inputs, training records, circuit files, compilers and prediction APIs.
- Published research shows these models can fail in ways that standard checks miss. Small input changes have fooled classifiers running on real superconducting qubits, and one published backdoor went undetected until the circuit was compiled.
- This post covers eight attack classes (seven from published research, one demonstrated in our lab), a red teaming playbook with threat models and a test for a real finding, layered defences, and small labs you can run on a laptop.
- Never call a wrong answer an attack until you have measured what the same circuit does with no attacker present. In quantum ML, noise and manipulation can look identical.

## Why Quantum ML needs its own red teaming

Suppose a customer asks you to assess a classifier behind an API. You send numbers and get a label back. Nothing looks unusual, except that part of the model is a quantum circuit running on someone else's hardware.

Your existing skills cover much of this. Authentication, cloud configuration, API limits and supply chain checks all still apply. If you have tested classical machine learning models, adversarial inputs and data poisoning will be familiar too.

Three things are new. The model is rewritten by a compiler before it runs. The hardware is noisy, and a provider usually operates it. And the same input can return different answers with nobody attacking it. This post explains, for security professionals new to the field, what these systems are, how they can be attacked and how to defend them. No physics background is assumed.

## A primer for newcomers: what Quantum ML is

Three topics are often confused. Post-quantum cryptography protects data against future quantum computers. Quantum ML for security uses quantum models to detect threats. This post is about a third topic: the security of the quantum models themselves.

Much of today's quantum ML is hybrid. A classical computer prepares the data and tunes the model, and a quantum circuit does part of the calculation. Three model families matter for security work:

| Family | What it does | What a tester should know |
| --- | --- | --- |
| Variational quantum classifier (VQC), also called a quantum neural network (QNN) | Encodes the input into qubits, applies a circuit with trained gate angles, and measures the result to choose a class. | The main target in published attack research, and in this post |
| Quantum kernel method | Uses a quantum circuit to measure how similar two inputs are, then passes the scores to a classical classifier. | Look closely at the encoding step, because every similarity score depends on it |
| Quantum convolutional neural network (QCNN) | Applies small circuits in layers, in a similar way to an image network. | Assess it as a VQC, and check which layers run on quantum hardware |

Six terms will appear throughout this post:

- **Qubit.** The basic unit of quantum information. An unknown qubit state cannot be read out in full or copied perfectly.
- **Gate.** An operation on one or more qubits, such as a rotation by an angle. The trained parameters of a quantum model are usually gate angles.
- **Encoding.** The step that turns classical data into a quantum state. Angle encoding uses each feature as a rotation. Amplitude encoding packs the whole input into the state.
- **Shot.** One run of the circuit and one measurement. A prediction usually comes from hundreds or thousands of shots.
- **Compilation.** Rewriting the circuit into the gates that a specific device supports. The result can look nothing like the original.
- **Backend.** The simulator or quantum processor that runs the compiled circuit.

### How a Quantum classifier makes a decision

The smallest useful example has one qubit. The input x is applied as a rotation, followed by a second rotation by a trained angle theta. The probability of measuring 1 is:

$$
p_1(x,\theta)=\sin^2\left(\frac{x+\theta}{2}\right)
$$

The model runs the circuit many times, counts how often it measured 1, and returns class 1 if that share is at least 0.5.

Every step in that sentence can be attacked: the input, the trained angle, the circuit that runs, the number of runs, the measurement and the threshold. The labs in this post use this model because you can check every answer by hand.

## From classical models to Quantum models

Red teaming a quantum classifier asks the same question as red teaming a classical one: can someone make it give the wrong answer, or give away something it should not? The mechanics are different.

| Aspect | Classical model | Quantum model |
| --- | --- | --- |
| What you review | Code and weights | Circuit, gate angles, compiled circuit and device settings |
| What runs in production | Usually the model you validated | A compiled version that you may never have seen |
| Same input, same answer? | Usually | Not guaranteed, because of shots and noise |
| Where it runs | Your servers or cloud tenant | Often a provider's device, reached through the cloud |
| Silent failure | Wrong output accepted as valid | Wrong output accepted as valid, or dismissed as noise |

The last row matters most. An attack can hide behind noise, and noise can be mistaken for an attack.

## The attack surface

A quantum ML system can be attacked at every stage, not only at the input. Attacks on training data, the circuit and the compiler (A3, A4, A5) are planted before the model runs and can be hard to see later. The others target the system as it runs.

![Every stage from training data to decision is an attack point: attacks A1 to A8 mapped to input, training data, trained circuit, compiler, quantum backend and decision](/assets/img/posts/qml-security/attack-surface.png)
_Attack points A1 to A8 across the quantum ML pipeline._

The numbers match the attack descriptions in the next section.

## Attacks and vulnerabilities, and how each one works

Attacks 1 to 7 below come from published research, some of it on real hardware and some only in simulation. Attack 8 is our own addition. It needs no quantum expertise, only write access to the settings that turn measurements into an answer, and we demonstrate it in the lab.

### 1. Adversarial inputs (small change, wrong class)

**What it is.** The attacker makes a small change to a valid input so that the model returns the wrong class. This is the classic adversarial example, applied to a quantum model.

**How the attack works.**

1. Obtain the circuit, or build a similar one offline.
2. Calculate which direction of change moves the output towards the wrong class. Quantum ML frameworks such as PennyLane calculate these gradients through the circuit.
3. Apply the change, keeping it inside the range the system accepts.

**Why it is dangerous.** It works on real hardware. Classifiers on ten superconducting qubits, with test accuracy up to 99%, were fooled by small perturbations. Adversarial training made them more robust to the same type of attack. ([Ren et al., Nature Computational Science, 2022](https://www.nature.com/articles/s43588-022-00351-9)) In PennyLane's own tutorial, a standard gradient attack cuts a four-class image classifier to around 10% accuracy on the attacked training images, which is worse than guessing. ([Wendlinger and Tscharke](https://pennylane.ai/demos/tutorial_adversarial_attacks_QML))

**Worked example.** A fictional sensor reports an angle. The true class changes at 1.35 radians, and the sensor may be wrong by up to 0.10 radians without changing the true class. The one-qubit model above is trained on 400 examples and tested on another 400.

| Condition | Decisions changed | Accuracy |
| --- | --: | --: |
| Clean input | 0 of 400 | 100.00% |
| Random change of 0.10 | 16 of 400 | 96.00% |
| Directed change of 0.10 | 35 of 400 | 91.25% |

A random test would have found less than half of the problem. In one of the changed cases, the reading moved from 1.2508 to 1.3508. The two quantum states are 99.75% similar by the standard measure (fidelity), and the class still changed. High similarity between states does not mean a stable decision.

**Run it yourself.** The script below trains the model and produces the table. It needs only Python's standard library and runs in about a second. You can also [download the script](/assets/img/posts/qml-security/qml_lab.py).

```python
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
```

Output from our run:

```text
theta=0.222 radians; learned boundary=1.348796
training samples=400; held-out samples=400; eps=0.1
test                   clean correct   flips  robust acc      ASR
clean                  400/400      0     100.00%     0.00%
random +/- eps         400/400     16      96.00%     4.00%
directed endpoints     400/400     35      91.25%     8.75%
shared -0.10           400/400     17      95.75%     4.25%

Near-boundary input x=1.348562, true_class=0
bit_flip=0.00, shots= 100, p1=0.49988, class1_runs=111/200
bit_flip=0.00, shots=1000, p1=0.49988, class1_runs=107/200
bit_flip=0.05, shots= 100, p1=0.49989, class1_runs=107/200
bit_flip=0.05, shots=1000, p1=0.49989, class1_runs=109/200

Witness x=1.250812, x'=1.350812, true=0, predictions=0->1, fidelity=0.997502
```

The last block of numbers shows sampling at work. For an input almost exactly on the boundary, repeated runs split close to 50/50, and 1,000 shots did not settle it.

### 2. Universal perturbations through shared preprocessing

**What it is.** The attacker prepares one change and applies it to every input, instead of calculating a new one each time.

**How the attack works.**

1. Learn a single perturbation offline that fools the model on many training inputs.
2. Insert it at a point that every input passes through, such as a preprocessing service or a sensor gateway.
3. Leave it in place. No further access to individual inputs is needed.

**Why it is dangerous.** One compromised component can affect every prediction. QuGAP demonstrated two forms: a fixed change added to the classical input, and a transformation applied to the quantum state itself. ([Anil et al., AAAI 2024](https://arxiv.org/abs/2402.08648)) The first needs influence over the data. The second needs influence over state preparation, which is a much stronger position.

**In the lab.** One shared offset of -0.10 changed 17 of 400 decisions, about the same as random changes (16). The total would not raise concern. The direction should: the offset can only push class 1 into class 0. If class 1 means "alarm", every error is a missed alarm. Always report results per class.

### 3. Training data poisoning

**What it is.** The attacker changes part of the training data so that the model learns the wrong boundary, or learns a hidden trigger.

**How the attack works.**

1. Gain influence over labels or records, for example as a data contributor.
2. Choose which records to change. QUID, a published attack, chooses labels by comparing the quantum states that the encoder produces.
3. Wait for the next training run.

**Why it is dangerous.** QUID needs to know the encoding circuit, but not the trained model, its parameters or the training procedure. In simulation, its authors report accuracy degradation of up to 92% compared with a clean model. ([Kundu and Ghosh, GLSVLSI 2025](https://arxiv.org/abs/2411.14412)) A later independent evaluation confirmed that it is effective without noise and weaker with it. The same study found that a backdoor planted through training persisted until noise broke the model itself. ([Nowmi et al., IEEE S&P 2026](https://arxiv.org/abs/2511.14989))

**Worked example.** The table compares two ways of flipping the same number of training labels in the one-qubit model. "Chosen" means class 1 records whose encoded states are furthest from class 0. This is a simplified illustration, not the QUID attack.

| Labels flipped | At random (mean of 10 runs) | Chosen |
| --- | --: | --: |
| 0% | 100.00% | 100.00% |
| 5% | 98.98% | 90.50% |
| 10% | 98.32% | 84.25% |

A check tuned for ordinary labelling mistakes would not expect the right-hand column. ([Script](/assets/img/posts/qml-security/qml_poison.py))

### 4. Circuit backdoors

**What it is.** The attacker hides a few extra gates around the model's encoding step. The model behaves normally until the backdoor is switched on.

**How the attack works.**

1. Insert a small number of gates that have no effect in normal use.
2. Gain influence over the configuration file that the compiler downloads for each device.
3. Add a few lines that change the angles of the hidden gates. These can be disguised as calibration settings. Every input then returns the class the attacker chose.

**Why it is dangerous.** This is how QTrojan works. It needs no training data and adds no trigger to the input, so input filters have nothing to find. ([Chu et al., 2023](https://arxiv.org/abs/2302.08090)) The evidence is mixed, though. The authors reported success in simulation on tasks with two and four classes, while the IEEE S&P 2026 evaluation found that the backdoor failed in its multi-class setting. ([Nowmi et al., 2026](https://arxiv.org/abs/2511.14989)) Test it on the customer's architecture before you rate the risk.

### 5. Backdoors that appear only after compilation

**What it is.** The circuit looks clean when it is reviewed. The malicious behaviour appears when the compiler rewrites it for the device.

**How the attack works.** Compilers can use approximate synthesis, which accepts a small difference from the original circuit in return for fewer error-prone gates. QDoor trains the model so that this small difference switches the backdoor on. After compilation, inputs that carry a trigger go to the attacker's chosen class, and other inputs behave normally.

**Why it is dangerous.** Reviewing the source circuit may not be enough. The authors report that earlier detection methods could not find QDoor in the uncompiled circuit. ([Chu et al., 2023](https://arxiv.org/abs/2307.09529))

**Worked example.** A two-qubit model is compiled twice. The second copy has one trained angle changed by 0.05 radians. MQT QCEC, an open-source equivalence checker, compares each result with the approved circuit:

```text
approved gates: {'ry': 4, 'cx': 1}
compiled gates: {'rz': 7, 'sx': 6, 'cx': 1, 'x': 1}
compiled EquivalenceCriterion.equivalent_up_to_global_phase
tampered EquivalenceCriterion.not_equivalent
```

Look at the gate counts. The honest version kept only one of its original gates, so a manual review or a text diff would tell you very little. The checker accepts the honest version, because a global phase has no effect on measurements, and rejects the altered one. ([Script](/assets/img/posts/qml-security/qml_compile.py))

This simple check has a limit. With approximate synthesis, some difference is expected, so you must agree on a tolerance and test behaviour as well. And if the backdoor is already in the approved circuit, both versions contain it and the check passes.

### 6. Model extraction through the prediction API

**What it is.** The attacker sends queries, records the answers and trains a copy of the model.

**How the attack works.**

1. Obtain ordinary customer access to the prediction service.
2. Send chosen inputs and collect the labels.
3. Clean out answers that noise made unreliable, then train a local copy.

**Why it is dangerous.** Companies may assume that physics protects them, because the no-cloning theorem says an unknown quantum state cannot be copied perfectly. The theorem says nothing about the labels an API returns. Those are classical, and anyone can record them. CopyQNN reports better copies than the leading earlier attack with 200 queries instead of 18,000, tested on a real 127-qubit IBM device. ([Fu et al., IJCNN 2025](https://arxiv.org/abs/2504.00366))

**Worked example.** The attacker sees only labels from the one-qubit model and searches for its boundary. The table shows how often the copy agrees with the original on unseen inputs, averaged over 200 runs.

| Queries | Exact answers | 1,000 shots | 100 shots |
| --: | --: | --: | --: |
| 4 | 97.00% | 96.87% | 96.41% |
| 8 | 99.75% | 99.31% | 97.84% |
| 12 | 100.00% | 99.38% | 97.78% |

Real models have many more parameters, so expect them to need more queries. The point is that, on average, noise slowed the attacker only slightly, and honest customers receive the same noisy answers. Noise is not an access control. ([Script](/assets/img/posts/qml-security/qml_extract.py))

### 7. Interference through shared hardware and calibration data

**What it is.** The attacker does not touch the model. They disturb the device it runs on, or falsify the information used to compensate for its errors.

**How the attack works.** There are two routes:

- **Crosstalk.** Operations on one qubit can disturb its neighbours. If two customers' jobs run on one chip at the same time, one can disturb the other. QubitHammer showed this on IBM and Rigetti devices using only the public interface. ([Tan et al., 2025](https://arxiv.org/abs/2504.07875)) Crosstalk can also leak information about a neighbour's circuit. ([Choudhury et al., NDSS 2025](https://www.ndss-symposium.org/wp-content/uploads/2025-2185-paper.pdf))
- **Calibration data.** Providers publish error rates, and customers use them to choose qubits and correct results. In simulation, misreported error rates led to poorer qubit choices and longer, less reliable circuits. Altered calibration values made one error-mitigation model less accurate. Neither study shows that a real provider's calibration service can be tampered with. ([Error rate misreporting, 2025](https://arxiv.org/abs/2504.04285); [Calibration trust boundary, 2026](https://arxiv.org/abs/2609.38713))

**Why it is dangerous.** The victim sees only a noisier device. The effect depends on the circuit, though: in one simulation, crosstalk strongly biased a quantum coin flip but barely affected a small classifier. ([Pulse-level simulation, 2025](https://arxiv.org/abs/2507.16181)) Running several customers on one chip at the same time is also still largely a proposal, so ask the provider how jobs are scheduled before you rate this risk.

**Worked example.** This lab contains no attacker at first, which is the point. A class 1 input close to the boundary (1.40 radians) runs on a perfect simulator. It then runs on a simulated device that misreads 1 as 0 in 10% of cases and 0 as 1 in 2%. The table shows how many of 200 runs gave the correct class.

| Condition | 100 shots | 1,000 shots | 10,000 shots |
| --- | --: | --: | --: |
| Perfect device | 143 | 187 | 200 |
| Device with readout error | 76 | 24 | 0 |
| Perfect device, input changed by 0.10 | 56 | 11 | 0 |
| Device with readout error, input changed by 0.10 | 21 | 0 | 0 |

On the perfect device, more shots fix the problem. On the faulty device, more shots make the model more consistently wrong. At 10,000 shots, a readout error and an adversarial input both give 0 correct runs out of 200. The output alone cannot tell you which one you are looking at. ([Script](/assets/img/posts/qml-security/qml_noise.py), requires Qiskit Aer)

### 8. Decision rule manipulation

After the circuit is measured, ordinary code turns counts into an answer. It sets the number of shots, the threshold, how ties are handled and which qubit is read as which output bit. An attacker who can edit those settings changes the decisions without touching the model.

In the lab, moving the threshold from 0.50 to 0.55 leaves the circuit, the angles and the training data unchanged. Accuracy falls from 100% to 95.75%, and all 17 errors are missed class 1 cases. At 0.60, 35 of 200 are missed. A circuit hash or equivalence check would pass every time. ([Script](/assets/img/posts/qml-security/qml_decision.py))

This is an easy test case for red teams. Find out where these settings are stored, who can change them, and whether anyone would notice.

### Built-in weaknesses an attacker can exploit

These are not attacks in themselves, but they give attackers room to hide:

- **Sampling uncertainty.** A finite number of shots gives a slightly different estimate each time. Inputs near the boundary can change class with no attacker involved.
- **Device drift.** Error rates change between calibrations. A result that held yesterday may not hold today.
- **Encoding choice.** In the IEEE S&P 2026 study, amplitude encoding gave the best clean accuracy, then collapsed under adversarial changes and noise. Shallow angle-encoded models were more stable. ([Nowmi et al., 2026](https://arxiv.org/abs/2511.14989))
- **Limited inspection.** On hardware, you cannot read the quantum state in the middle of a circuit without disturbing it. Debugging depends on simulators, which do not match the device perfectly.

Not every result points towards weakness. Theory shows that some quantum classifiers are [protected under specific conditions](https://www.nature.com/articles/s41534-025-01129-3), and a [20-qubit hardware benchmark](https://arxiv.org/abs/2505.16714) measured higher robustness than comparable classical networks. Test the customer's system instead of assuming the answer.

### How this fits existing AI security frameworks

[MITRE ATLAS](https://atlas.mitre.org/) already names the general technique behind most of these attacks:

| Attack | Closest ATLAS technique (July 2026 release) |
| --- | --- |
| 1, 2 | AML.T0043 Craft Adversarial Data, used for AML.T0015 Evade AI Model |
| 3 | AML.T0020 Training Data Poisoning |
| 4 | AML.T0018 Manipulate AI Model |
| 5 | AML.T0010 AI Supply Chain Compromise |
| 6 | AML.T0024.002 Extract AI Model |
| 7, 8 | No close match that we could find; record separately |

The mapping is ours. These are general techniques, so they do not describe the quantum-specific steps. For those, use the [quantum ML kill chain](https://arxiv.org/abs/2507.08623) by Debus et al. (2025). It takes ATLAS as its model and adds physical-level threats such as crosstalk and side channels.

## A red teaming playbook for Quantum ML

An engagement on a quantum ML system follows the same discipline as any other assessment, with one addition: measure normal behaviour before you attack anything.

1. **Define the decision at risk.** Identify what the label drives, such as an alarm, a diagnosis or a transaction. Agree on what counts as harmful, and on which input changes leave the true class unchanged.
2. **Map the pipeline.** Record the encoding, circuit source, trained angles, compiler and version, backend, shot count, calibration source and decision rule. Note who can change each one.
3. **Set the threat model.** Decide what the attacker can touch. Obtain written approval from the customer, and from the hardware provider if you will run modified workloads.
4. **Build the baseline.** Run clean inputs on an exact simulator, then with realistic shots, then with realistic noise. This is your "no attacker" reference.
5. **Check integrity.** Hash the circuit, angles and settings. Compare the approved circuit with the compiled one.
6. **Run the attacks that fit.** Start with random changes, then directed ones, at the same size. Test poisoning only on a disposable copy of the pipeline, and agree on a query budget for extraction.
7. **Test the detectors.** For every successful attack, check whether input validation, drift monitoring, integrity checks or rate limits raised an alert.
8. **Report in business terms.** Express each finding as "change X caused wrong decision Y in Z% of cases, beyond the noise baseline, undetected by control W".

### Threat models

State the attacker's access before testing. A weakness that needs access to the build server is not equivalent to one reachable from a public API.

| Threat model | What the attacker can do | Attacks it enables |
| --- | --- | --- |
| Black-box | Query the prediction API | 1 (query-based), 6 |
| Grey-box | Know the encoding or part of the design; influence preprocessing | 1, 2 |
| White-box | Read the circuit, angles and gradients | 1, 2 |
| Supply chain | Influence datasets, circuit files, libraries or the compiler | 3, 4, 5 |
| Co-tenant or provider | Share the device, or control its calibration data | 7 |
| Insider | Edit training data, circuits or configuration | 3, 4, 5, 8 |

### What counts as a real finding

A changed label alone is not a finding. A security-relevant failure needs all three of these conditions:

1. **The answer is wrong.** The true class did not change, and the model's answer did.
2. **Noise does not explain it.** The failure rate under attack is clearly higher than the baseline on the same circuit, device and shot count.
3. **A realistic attacker caused it.** The change is possible within the stated threat model.

$$
R_{attack} - R_{baseline} > \delta
$$

R is the failure rate and delta is the margin you agreed with the customer. Set it above the variation you see between repeated baseline runs.

| Baseline (no attacker) | Under attack | Meaning |
| --- | --- | --- |
| Stable | Stable | No weakness observed at this budget |
| Unstable | Equally unstable | Reliability problem, not an attack |
| Stable | Fails | Security finding |
| Unstable | Fails more often | Both; report them separately |

Useful metrics to report: clean and attacked accuracy, results per class, input change in real units, shots and repetitions, circuit executions, queries used, and calibration date. "Fidelity" can mean similarity between two states or agreement between two models, so say which.

### Tools you can use

We did not find a single mature tool that covers a whole quantum ML assessment. In practice, you combine several, and each one answers a different question.

| Tool | Use it for | Status |
| --- | --- | --- |
| [PennyLane](https://pennylane.ai/demos/tutorial_adversarial_attacks_QML) | Building test models and gradient attacks | Maintained framework with an adversarial tutorial |
| [Qiskit Aer](https://github.com/Qiskit/qiskit-aer) | Shot and noise baselines | Maintained; used in this post |
| [MQT QCEC](https://github.com/munich-quantum-toolkit/qcec) | Comparing approved and compiled circuits | Maintained; used in this post |
| [SoK-QML](https://github.com/IQSeC-Lab/SoK-QML) | Published evasion, poisoning and backdoor experiments | Research code |
| [QuGAP](https://github.com/Idsl-group/QuGAP) | Universal perturbations | Research code; needs a CUDA GPU |
| [VeriQR](https://github.com/veriq-toolkit/VeriQR) | Proving robustness within a set distance | Research tool; involved Ubuntu build |
| [QuanTest](https://github.com/am0x00/quantest) | Generating test inputs guided by entanglement | Research code; old dependencies |

For the four research tools, we looked at the repositories and their documentation but did not run them. Treat them as untrusted code. QuGAP ships pickled model files, and loading a pickle can execute code, so use an isolated machine with no customer data.

## How to secure Quantum ML

No single control stops all eight attacks. The defences below are layered, and the table maps each one to the attack it addresses.

| Attack | Primary defence | Maturity |
| --- | --- | --- |
| Adversarial inputs | Adversarial training; an "uncertain" result near the boundary; input validation | Adversarial training tested on hardware |
| Universal perturbations | Integrity checks on shared preprocessing; per-class monitoring | Standard engineering practice |
| Training data poisoning | Label provenance; retraining approval; a protected test set | Standard practice; quantum-specific detection is still research |
| Circuit backdoors | Signed circuits, parameters and compiler configuration; two-person review | Standard practice |
| Compiler-stage backdoors | Pinned compiler; equivalence check; behavioural tests after compilation | Tools available; approximate synthesis remains difficult |
| Model extraction | Authentication, query limits and monitoring; labels only | Standard practice |
| Shared hardware and calibration | Dedicated device time; independent calibration checks; known-answer test circuits | Calibration checks proposed in research; the rest is standard practice |
| Decision rule manipulation | Signed configuration; alerts on any change to shots or thresholds | Simple to apply |

### Protect the circuit as you protect code

Treat the circuit, trained angles, encoding, compiler settings and decision rule as one signed release. Keep them under version control with two-person review. After compilation, compare the result with the approved version before it can run. A timeout or an inconclusive result is not a pass.

### Know what normal looks like

Keep a small set of inputs with known answers and run them on a schedule, on the same device and with the same shot count as production. When the results move, you will know whether the device drifted before anyone claims an attack. This is one of the cheapest controls in this post.

### Do not rely on noise as a defence

Noise weakened one poisoning attack in the IEEE S&P 2026 study, but it did not remove a trained backdoor and it damaged amplitude-encoded models. The authors call it an unreliable defence. In our lab, sampling noise barely slowed model extraction on average.

### Let the model say "uncertain"

Inputs near the boundary are where small input changes, noise and sampling have the most effect. If the measured share is close to the threshold, return "uncertain" and send the case to a person or a second check. Agree on the margin with the business owner.

### Prove bounds where the stakes justify it

An attack that fails proves nothing about the next one. Formal verification can. If two quantum states differ by a trace distance T, no measurement can change a probability by more than T. So a prediction further than T from the threshold cannot be flipped by any change within that distance.

In the lab, the directed attack broke 35 of 400 decisions, and this rule certifies the other 365. ([Script](/assets/img/posts/qml-security/qml_certify.py)) On larger models, expect a gap between what you can break and what you can prove, and report it. VeriQR automates robustness proofs for quantum ML models. ([Lin et al., FM 2024](https://arxiv.org/abs/2407.13533)) A certificate covers only the circuit, distance and noise model it was calculated for. Ours assumes exact probabilities, with no noise or sampling error.

### Never accept a model on clean accuracy alone

The lab model scored 100% on clean data and still failed under small input changes, readout error and a changed threshold. Require results per class, under realistic noise, and on the compiled circuit.

## If you are new to this

You do not need a physics degree. You need to be able to read a circuit, understand what a measurement means, and ask the questions you already ask of any system. A practical order:

1. **Run the first lab.** Change the allowed error or the class boundary, and predict the result before you run it.
2. **Tamper with a circuit.** Edit one angle in the compilation script and watch the checker catch it. If you come from infrastructure or application testing, this will feel the most familiar.
3. **Separate noise from attack.** Change the error rates in the noise script until you can explain every row.
4. **Complete the [PennyLane adversarial tutorial](https://pennylane.ai/demos/tutorial_adversarial_attacks_QML).** It moves you from one qubit to a realistic classifier.
5. **Read [SoK-QML](https://arxiv.org/abs/2511.14989) and the [kill chain paper](https://arxiv.org/abs/2507.08623).** Together they give a good overview of the field. Then choose one published experiment and reproduce it.

To set up the labs, save all the scripts in one folder. Most need only Python. The compilation and noise scripts also need three packages, shown here with the versions used for this post on Python 3.13:

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install "qiskit==2.6.3" "qiskit-aer==0.18.4" "mqt.qcec==3.12.1"
python qml_lab.py
```

## Conclusion

Quantum ML sounds as if it belongs to physicists. Most of the attacks in this post do not. They change a label, a file, a build step, a threshold or an input, and they succeed if nobody checks. So the useful question for a red team is not whether the qubits work, but which circuit actually ran, what it was fed, and how you would know if either had changed.

For teams starting out, we would begin with three actions: record a "no attacker" baseline on the real device, compare every compiled circuit with the approved one, and put training data, circuits and decision settings under signed change control.

The qubit changes how the answer is computed. It does not change the need to ask whether you can trust it.

## Sources

- Ren et al., [Experimental quantum adversarial learning with programmable superconducting qubits](https://www.nature.com/articles/s43588-022-00351-9), Nature Computational Science, 2022
- Wendlinger, Tscharke and Debus, [A Comparative Analysis of Adversarial Robustness for Quantum and Classical Machine Learning Models](https://arxiv.org/abs/2404.16154), 2024
- Wendlinger and Tscharke, [Adversarial attacks and robustness for quantum machine learning](https://pennylane.ai/demos/tutorial_adversarial_attacks_QML), PennyLane tutorial
- Anil, Vinod and Narayan, [Generating Universal Adversarial Perturbations for Quantum Classifiers](https://arxiv.org/abs/2402.08648), AAAI 2024
- Kundu and Ghosh, [Adversarial Data Poisoning Attacks on Quantum Machine Learning in the NISQ Era](https://arxiv.org/abs/2411.14412), GLSVLSI 2025
- Nowmi et al., [SoK: Critical Evaluation of Quantum Machine Learning for Adversarial Robustness](https://arxiv.org/abs/2511.14989), IEEE S&P 2026
- Chu, Jiang, Swany and Chen, [QTrojan: A Circuit Backdoor Against Quantum Neural Networks](https://arxiv.org/abs/2302.08090), 2023
- Chu, Chen, Richerme and Jiang, [QDoor: Exploiting Approximate Synthesis for Backdoor Attacks in Quantum Neural Networks](https://arxiv.org/abs/2307.09529), 2023
- Fu et al., [CopyQNN: Quantum Neural Network Extraction Attack under Varying Quantum Noise](https://arxiv.org/abs/2504.00366), IJCNN 2025
- Tan et al., [QubitHammer: Remotely Inducing Qubit State Change on Superconducting Quantum Computers](https://arxiv.org/abs/2504.07875), 2025
- Choudhury et al., [Crosstalk-induced Side Channel Threats in Multi-Tenant NISQ Computers](https://www.ndss-symposium.org/wp-content/uploads/2025-2185-paper.pdf), NDSS 2025
- Shubha and Farheen, [Pulse-Level Simulation of Crosstalk Attacks on Superconducting Quantum Hardware](https://arxiv.org/abs/2507.16181), 2025
- Das and Ghosh, [Impact of Error Rate Misreporting on Resource Allocation in Multi-tenant Quantum Computing and Defense](https://arxiv.org/abs/2504.04285), 2025
- Zhang et al., [When Error Mitigation Makes Things Worse: Budget-Aware Evaluation, Extrapolation Failure, and the Calibration Trust Boundary](https://arxiv.org/abs/2609.38713), 2026
- Debus et al., [Entangled Threats: A Unified Kill Chain Model for Quantum Machine Learning Security](https://arxiv.org/abs/2507.08623), QCE 2025
- Lin et al., [VeriQR: A Robustness Verification Tool for Quantum Machine Learning Models](https://arxiv.org/abs/2407.13533), FM 2024
- Shi et al., [QuanTest: Entanglement-Guided Testing of Quantum Neural Network Systems](https://doi.org/10.1145/3688840), ACM TOSEM
- Dowling et al., [Adversarial robustness guarantees for quantum classifiers](https://www.nature.com/articles/s41534-025-01129-3), npj Quantum Information, 2026
- Zhang et al., [Experimental robustness benchmarking of quantum neural networks on a superconducting quantum processor](https://arxiv.org/abs/2505.16714), 2025
- Kustiawan and Ghauth, [Adversarial Robustness in Quantum Machine Learning: A Scoping Review](https://www.mdpi.com/2073-431X/15/4/233), Computers, 2026

