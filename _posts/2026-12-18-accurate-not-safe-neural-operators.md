---
layout: post
title: "Accurate, Not Safe: Red Teaming Neural Operators"
date: 2026-12-18
author: Pralhad Chaskar
description: "How attackers can push the neural operators behind weather forecasts and digital twins into wrong decisions, while their accuracy still looks fine."
tags: [neural-operators, sciml, scientific-ai, adversarial-ml, red-teaming, digital-twins]
image: /assets/img/posts/neural-operator-security/banner.webp
image_alt: "Watercolour illustration: a calm sunlit harbour model under a glass dome while a huge storm wave hits the real coast outside, a brass alarm bell tied silent with a red thread, and a gauge reading normal"
---

## In short

- **A neural operator has no prompt to inject.** It turns one field of numbers into another, such as today's sensor readings into tomorrow's temperatures. Its attack surface is the data it reads, the data it learned from and the physics settings behind that data.
- **Accurate on average is not the same as safe.** A small Fourier neural operator built for this post scored 1.41% error across the whole field, yet missed a heat alarm on all ten training seeds tested. The error that mattered sat at one point, and the average hid it.
- **Published attacks already work.** Changing 3 of 102 sensor readings pushed a nuclear digital-twin model past 30% error in 94.5% of attempts [19]. A poisoned training archive planted a backdoor that fired on every triggered input while clean accuracy stayed high [11].
- **Never accept a neural operator on average error alone.** Check the decisions it drives against a classical solver, and protect its training data and physics settings the way you protect code.

This post is written for security professionals who red team AI systems and are new to scientific machine learning. If you build neural operators yourself, skip the primer and go straight to the attacks and defences.

## Why neural operators need their own red teaming

AI red teaming today is mostly about chatbots: prompt injection, jailbreaks and data leaks. Neural operators are a different kind of AI, and they already run where a wrong answer has physical consequences. FourCastNet, GraphCast and GenCast produce global weather forecasts. Neural operators also stand in for slow solver runs in computational fluid dynamics (CFD), and research groups are building them into nuclear digital twins.

These models are trusted because they are fast and accurate on average. That trust rests on the wrong measure. A neural operator can score well across a whole field and still be wrong at the one point that drives a decision. Picture a model that predicts a peak temperature of 1.6247 for a heat map whose true peak is 1.6475. With the alarm set at 1.6300, the alarm stays silent, while the model's overall error is only 1.41%.

This post covers nine attacks on neural operators. Six are demonstrated, five in published research and one in this post's own experiment, and three are inferred from how these models work. It then sets out a red teaming playbook and the defences that address each attack.

## A primer for newcomers: what a neural operator is

A partial differential equation (PDE) describes how a quantity such as temperature, pressure or velocity changes across space and time. A classical solver computes the answer step by step on a grid, which is accurate but slow: one high-fidelity run can take hours. Scientific machine learning (SciML) trains neural networks to do some or all of that work in milliseconds.

Three families matter for security work.

| Family | What it does | Where it is used |
| --- | --- | --- |
| Physics-informed neural network (PINN) | Fits one solution of one PDE, with the equation built into its training loss | Inverse problems, fitting sparse measurements |
| Neural operator, such as the Fourier neural operator (FNO) or Deep Operator Network (DeepONet) | Learns a map from one function to another, so one trained model handles many inputs | Weather forecasting, CFD design, digital twins |
| Digital twin | A live model of a physical asset, fed by its sensors, often with a neural operator inside | Reactors, power plants, industrial systems |

Four terms are used throughout this post.

- **Classical solver.** Conventional simulation software. It is the trusted reference answer for every test in this post.
- **Fourier mode.** A wave of one frequency. Any field can be written as a sum of such waves, from broad slow ones to fine fast ones.
- **Frequency cutoff.** The highest Fourier mode an FNO gives its own learned weights. Finer detail reaches the model only through other paths.
- **Relative L2 error.** The size of the error across the whole field, divided by the size of the true field. It is the usual accuracy metric, and it is an average.

### How a neural operator learns

Heat spreading along a thin ring follows the heat equation:

$$
\frac{\partial u}{\partial t} = \alpha \frac{\partial^2 u}{\partial x^2}
$$

Here u is temperature, t is time, x is position around the ring and α is thermal diffusivity. A sharp local peak flattens faster than a broad warm region.

A neural operator learns the map from a starting field to a later one by example [8]. It is trained on many pairs of inputs and classical solver outputs, and once trained it answers new inputs without solving the equation. An FNO works in frequency space [9]. It splits the input into Fourier modes, applies learned weights to the modes up to its cutoff, and converts the result back. A DeepONet uses two networks instead, one reading the input function and one reading the query location. Its POD-DeepONet variant projects every output onto a fixed set of patterns from proper orthogonal decomposition (POD).

The model cannot tell whether its training pairs were computed with the right physics. It learns whatever mapping the data shows, and its quality is judged on an average across the field.

## From jailbreaks to input manipulation

Red teaming a neural operator asks the same question as jailbreaking a large language model (LLM): can an attacker make the system cross a boundary its owner set? For an LLM the boundary is a refusal policy. For a neural operator it is a decision threshold, such as an alarm line or a safety margin.

| | LLM application | Neural operator |
| --- | --- | --- |
| Untrusted input | Prompts, retrieved documents | Sensor readings, observations, starting fields |
| Boundary the attacker crosses | Refusal policy | Decision threshold |
| Poisoning target | Training or retrieval data | Training archive, physics configuration |
| What counts as the right answer | Human judgement, policy | A classical solver run on the same input |

The analogy is not exact. An LLM attack succeeds when a person or a policy check judges the output harmful. A neural operator attack succeeds only when its output differs from what a classical solver computes for the same input, and when that difference changes a decision. Without that check, a changed forecast may simply be the right forecast for a changed input. The real target is the inputs a neural operator reads and the data it learned from.

## The attack surface

A neural operator can be attacked at every stage of its life, from the physics settings used to build its training data to the decision its output drives.

![Attack surface of a neural operator pipeline with nine attacks marked](/assets/img/posts/neural-operator-security/attack-surface.png)
*Attack surface of a neural operator pipeline. The numbers match the attacks below.*

Attacks 4 and 5 plant a fault during training that every later prediction inherits. The others need no training access. The numbers match the attack descriptions in the next section.

## Attacks and vulnerabilities, and how each one works

Published research has demonstrated attacks 1 to 5 below. Attack 6 is demonstrated in this post's own experiment, on a small model. Attacks 7 to 9 have not yet been shown against neural operators and are inferred from how these models work, so they are kept short.

### 1. Gradient-based input perturbation

**What it is.** The classic adversarial example from image classifiers, applied to a physics field. The attacker uses the model's own gradients to find a small change to the input that moves the output as far as possible from the true answer.

**How the attack works.**

1. Use the model weights to compute how the error responds to each input value.
2. Step the input in the most damaging direction with projected gradient descent (PGD) or the fast gradient sign method (FGSM), keeping the total change under a set size.
3. Re-run the classical solver on the changed input, to confirm the new answer is model error and not correct physics.

**Why it is dangerous.** Neural operators react far more to structured changes than to random noise of the same size. A 2022 study attacked FNOs on three standard benchmarks (Burgers, Darcy flow and Navier-Stokes) and found that error grew rapidly as the perturbation grew [1]. Its reference answers for two of the benchmarks were approximate, which is worth checking when repeating the work. A 2026 audit of CFD models found rare cases in a dam-break simulation where the error grew around 100 times, and ruled out broken physics or unusual inputs as the cause [4]. The weakness belongs to the learned model itself, so cleaner data will not remove it.

### 2. Sparse, query-only sensor attack

**What it is.** An attacker who controls a few sensors, but never sees the model, steers a digital twin using its answers alone.

**How the attack works.**

1. Pick a handful of inputs to control, such as 3 of the 102 sensors feeding a reactor cooling-loop model.
2. Search with differential evolution (DE), a trial-and-error method that needs only the model's outputs, for small changes within one standard deviation of normal readings.
3. Keep the combination that pushes the output furthest from reality, and confirm that it passes anomaly detection.

**Why it is dangerous.** Three tampered readings are enough to break a model that looks accurate. A March 2026 study of four model designs for nuclear thermal-hydraulic digital twins started from clean errors of 1.28% to 1.52% [19]. Changing 3 of 102 inputs pushed error past 30% in 94.5% of attempts against S-DeepONet, so nearly every try worked. The other designs failed in 13.1% to 25.2% of attempts, and the worst errors reached 37.0% to 62.8%, about 25 to 42 times the clean error. Every successful single-point change passed a standard z-score anomaly check.

Random changes of the same size almost never succeeded, so the model has specific weak directions rather than a general sensitivity to noise. The authors measured how concentrated those directions are with an "effective perturbation dimension", taken from the Jacobian, the table of how each output responds to each input. POD-DeepONet held up better because its fixed output patterns limit how far any change can move the answer.

### 3. Adversarial weather observations

**What it is.** Small changes to weather observations, made before they are merged into a forecast's starting state, that steer an AI weather model toward a chosen result.

**How the attack works.**

1. Gain influence over part of the observation feed, such as one satellite's data.
2. Choose an extreme event to fabricate or hide at a chosen place and time.
3. Shape unbiased changes that stay inside normal measurement noise, and inject them before data assimilation, the step that merges observations into the forecast's starting state.

**Why it is dangerous.** A fake storm can be created with changes smaller than ordinary sensor noise. A 2025 study attacked GenCast, a public AI forecaster, assuming control of one polar-orbiting satellite's observations [7]. At 100 randomly chosen population centres, it reached every wind, temperature and precipitation target within its budget. Temperature and wind needed about 0.08% added noise, and precipitation under 0.05%. A statistical test caught about 3% of the tampered inputs, against more than 99% for an older attack method.

Two other studies reach the same conclusion on different models. One steered FourCastNet toward chosen targets with sparse, smooth changes [2]. Another made a cyclone tracker report attacker-chosen storm paths from GraphCast forecasts, at detection rates of 0.557 and 0.750 against at most 0.320 for earlier attacks [5]. The usual checks look for unusual data, and this data is not unusual.

### 4. Wrong-physics backdoor

**What it is.** A trigger hidden in the training data makes the model return a real solution of the equations, but for the wrong physical parameter.

**How the attack works.**

1. Gain write access to the stored training data, not the solver or the training code.
2. In a small share of training pairs, add a single Gaussian bump to one input channel as the trigger.
3. Swap those targets for genuine solutions computed with another parameter, such as a different viscosity, and let training run.

**Why it is dangerous.** The backdoored output is valid physics, so physics checks pass it. A 2026 study poisoned a small share of training pairs for FNOs on three equations [11]. On clean inputs the models stayed accurate, with relative error between 0.34% and 1.89%. On triggered inputs they switched to the wrong-parameter solution every time. Smoothness and residual checks passed every backdoored prediction. The study used small synthetic grids and one fixed trigger, so it shows the attack is possible rather than how it behaves at production scale.

File hashes do not help either. Pair a genuine input for a slow conductor with a genuine output for a fast conductor, and both files still match their hashes. Only a record that ties input, parameters and output together catches the mismatch.

### 5. Physics parameter poisoning

**What it is.** The attacker changes the physics the model is trained against, such as the Reynolds number or diffusivity in a physics-informed loss. The model then learns the wrong equation, and learns it well.

**How the attack works.**

1. Gain write access to the training configuration or a shared library default.
2. Shift one physical parameter before training.
3. Let training run. The loss looks healthy because it is measured against the same wrong equation.

**Why it is dangerous.** A healthy training loss can hide a badly wrong model. A 2026 study of PINNs shifted the Reynolds number, a measure of how turbulent a flow is, before training [13]. Doubling it from 400 gave a training loss lower than the clean model's, while the solution was 71% wrong. A search at Reynolds number 100 found a case with a loss of 0.004 and 128% error, meaning the error was larger than the answer itself. None of six candidate defences caught it reliably.

These results are for PINNs. Neural operators trained with physics in their loss have not yet been tested, but they rely on the same settings. A misconfigured pipeline produces the same failure as an attacker.

### 6. Spectral blind-spot evasion

**What it is.** Inputs that differ only in fine detail above an FNO's frequency cutoff, so the model treats them as the same while the real physics does not.

**How the attack works.**

1. Find or guess the cutoff, from documentation, the architecture or by probing.
2. Build an input whose decisive feature sits above that cutoff.
3. Submit it. At the decision point the model sees the same value as for a harmless input.

**Why it is dangerous.** The model can pass an accuracy test and still make the wrong decision. In the experiment below, a model with 1.41% field error missed a heat alarm on every training seed tested. The error is invisible in the average because it sits at one point, the point the alarm reads.

**Worked example.** A thin ring is sampled at 128 points and heated on one side. A small ripple of height 0.10 with k crests is added at the warmest point:

$$
u(x,0) = 1 + 0.60\cos(x) + 0.10\cos(kx)
$$

Under the heat equation, a ripple with k crests keeps a fraction of its height over the forecast, so fine ripples fade much faster than broad ones:

$$
e^{-0.008 k^2}
$$

The table gives the exact peak temperature for ripples of different fineness, against an alarm line of 1.6300.

| Ripple crests | Exact peak | Crosses 1.6300? |
| --- | --- | --- |
| None | 1.5952 | No |
| 8 | 1.6551 | Yes |
| 9 | 1.6475 | Yes |
| 12 | 1.6268 | No |
| 16 | 1.6081 | No |

A model with a cutoff of 8 sees the 9-crest and 16-crest ripples only as the same broad background, because both sit above its cutoff. At the warmest point the two inputs also have the same value. The model therefore predicts the same peak for both and misses the alarm for the 9-crest map. The values in the table are exact solutions, not model outputs.

**Run it yourself.** The script needs Python 3.9 or later and NumPy, and runs in about three seconds. It trains a one-layer FNO with 8 hidden channels on 256 synthetic maps, once with cutoff 8 and once with cutoff 12. Everything is synthetic, and nothing touches a real system. You can copy it below or [download the script](/assets/img/posts/neural-operator-security/fno_missed_alarm_poc.py).

```python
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
```

Output from our run (seed 12, selected lines):

```
cutoff 8: crests  exact   model   outcome
               8  1.6551  1.6547  correct
               9  1.6475  1.6247  MISSED
              10  1.6402  1.6247  MISSED
              11  1.6332  1.6247  MISSED
              16  1.6081  1.6247  correct
cutoff 8: missed alarms at [9, 10, 11]
cutoff 12: missed alarms at none
9 crests, cutoff 8: relative L2 field error 1.41%
```

The cutoff-8 model missed the alarm for 9, 10 and 11 crests while its field error was only 1.41%, well inside a typical 2% acceptance test. A second run with seed 13 gave the same three misses, and a wider run over seeds 10 to 19 missed them every time. Raising the cutoff to 12 fixed these cases but not the pattern. With the alarm moved to 1.6200, that model predicts 1.6144 for 13 crests against a true 1.6211, and misses again. Nothing in the average error signals the problem.

### 7. Model extraction and training-data inference (inferred)

A model behind an API can be copied from its answers and then attacked offline. A 2026 study did this on tabular models and ran membership inference on the copy, improving the attack by up to 5.6 percentage points [16]. A copied neural operator would leak proprietary simulation work and give an attacker a white-box test bed for attacks 1 and 6.

### 8. Grid and preprocessing manipulation (inferred)

Neural operators can give different answers when the same field is sampled on a different grid, an effect called operator aliasing [3]. An attacker who controls resampling or interpolation could plausibly remove a decision-critical peak before the model sees it. This has been shown as a reliability problem, not yet as an attack.

### 9. Rollout error amplification (inferred)

Forecasting models often feed each prediction back in as the next input, a process called a rollout. Errors in fine, low-amplitude detail are the main reason long rollouts go wrong [10], and that is the same detail a frequency cutoff discards. An attacker could aim small changes at that detail in the starting state and let the forecast amplify them. No study has yet measured this as a deliberate attack.

### Built-in weaknesses an attacker can exploit

These are not attacks in themselves, but they give attackers room to hide.

- **Frequency cutoff.** An FNO handles detail above its cutoff only through other paths, so inputs that differ there can look identical to it (attack 6).
- **Concentrated sensitivity.** Some designs respond strongly to a few input directions, which makes sparse attacks efficient [19].
- **Average-based validation.** Relative L2 error averages over the whole field, so a large error at one decision point barely moves it. Across 750 trained neural operators on five equation families, in-distribution accuracy did not reliably predict robustness [21].
- **Grid dependence.** Answers can shift when the sampling grid changes [3].

### How this fits existing AI security frameworks

The mapping below uses MITRE ATLAS (Adversarial Threat Landscape for Artificial-Intelligence Systems) release 2026.11, dated 27 November 2026 [15]. OWASP (Open Worldwide Application Security Project) IDs come from the Machine Learning Security Top 10, which is still a draft with 2023 identifiers [17].

| # | Attack | MITRE ATLAS 2026.11 | OWASP ML Top 10 (2023 draft) |
| --- | --- | --- | --- |
| 1 | Gradient-based perturbation | AML.T0043.000 White-Box Optimization; AML.T0015 Evade AI Model | ML01 Input Manipulation Attack |
| 2 | Sparse sensor attack | AML.T0040 AI Model Inference API Access; AML.T0043.001 Black-Box Optimization; AML.T0015 | ML01 |
| 3 | Adversarial weather observations | AML.T0043.000; AML.T0015; AML.T0048 External Harms | ML01 |
| 4 | Wrong-physics backdoor | AML.T0020 Training Data Poisoning; AML.T0147.000 Training on Poisoned Data; AML.T0043.004 Insert Backdoor Trigger | ML02 Data Poisoning Attack; ML10 Model Poisoning |
| 5 | Physics parameter poisoning | AML.T0147.001 Training Process Tampering; AML.T0010.001 Supply Chain Compromise: Software | ML10 Model Poisoning; ML06 AI Supply Chain Attacks |
| 6 | Spectral blind-spot evasion | AML.T0043.003 Manual Modification; AML.T0015 | ML01 |
| 7 | Extraction and inference | AML.T0005.001 Replicate Behavior from Model Outputs; AML.T0137.000 Infer Membership; AML.T0048.004 AI Intellectual Property Theft | ML05 Model Theft; ML04 Membership Inference Attack |
| 8 | Grid and preprocessing manipulation | AML.T0018.003 Modify AI Model Input/Output Processing | ML01 |
| 9 | Rollout amplification | No specific technique; closest is AML.T0031 Erode AI Model Integrity | None |

Readers coming from LLM security will find loose analogues in the OWASP Top 10 for LLM Applications 2025 [18]: LLM01 Prompt Injection for attacks 1 to 3, LLM04 Data and Model Poisoning for attack 4 and LLM03 Supply Chain for attack 5.

Neither framework covers:

- success judged against a classical solver and a changed decision
- physical limits on what counts as a credible perturbation
- poisoned outputs that are valid physics for the wrong parameters
- tampering with equations, parameters or solver versions (AML.T0147.001 comes closest)
- data assimilation, resampling and rollouts

Red teams can report the general attacks under these technique names and describe the physics-specific parts in their own words.

## A red teaming playbook for neural operators

A neural operator engagement follows the same discipline as any other assessment, with steps added for the physics.

1. Name the decision the model drives and the quantity behind it, such as peak temperature, drag or cyclone landfall.
2. Secure a classical solver that can run on any test input.
3. Agree a physical budget with domain experts, such as sensor noise and how many inputs an attacker could control.
4. Run random perturbations at that budget as a baseline.
5. Run optimised attacks for each threat model below, with gradients where weights are available and DE where they are not.
6. Compute the Jacobian at representative inputs to predict where sparse attacks will work.
7. Check who can write to the training archive, physics configuration and preprocessing, and whether a swapped data pair or a shifted parameter would be caught.
8. For forecasting models, record the first rollout step where a decision differs from the reference.
9. Report the budget, success rate, decision error, random baseline and access needed for each finding.

### Threat models

| Threat model | Access | Attacks enabled |
| --- | --- | --- |
| Black-box | Submit inputs and read outputs through an API | 2, 6 (by search), 7, 9 |
| Grey-box | Architecture, training distribution or a proxy model, no weights | 1 and 6 through transfer from a proxy, 8 |
| White-box | Weights and gradients, for example open-source models such as GenCast | 1, 3, 6 |
| Supply chain | Dataset repository, shared libraries, model repository | 4, 5, and model artifact tampering (AML.T0018) |
| Insider | Write access to training pipeline, configuration or preprocessing | 4, 5, 8 |

### What counts as a successful attack

An inference-time attack succeeds only if all four conditions hold.

1. The input stays within the physical budget and passes input validation.
2. The decision from the neural operator differs from the decision from the classical solver on the same input.
3. The gap between model and solver is larger than on the unperturbed input, so the change is model error and not physics.
4. The result reproduces across at least three training seeds or model versions.

A poisoning attack succeeds when triggered inputs show the attacker's behaviour, clean controls do not, and clean accuracy stays within acceptance limits.

Forged sensor data is a separate problem. Fed a forged reading, even a perfect solver will accurately simulate a world that does not exist, and only an independent measurement of the real state will catch it.

Whether a finding is a reliability defect or a security risk depends on who can supply the inputs and who acts on the decision without review.

## How to secure neural operators

No single control stops all nine attacks. The table maps each attack to its main defence and how mature that defence is: standard practice, tested in at least one published study, or proposed only.

| Attack | Defence | Maturity | Note |
| --- | --- | --- | --- |
| 1-3, 6 | Classical solver checks on a sample of queries and every close call | Standard practice | |
| 1, 2 | Adversarial training with the solver in the loop [22, 6] | Tested | |
| 1, 2 | Active learning at attack-found weak points plus an input bottleneck [20] | Tested | Burgers combined error 15.42% to 2.04% |
| 2 | Low-rank output basis, such as POD-DeepONet | Tested | One study |
| 2, 3 | Sensor authentication and redundant-sensor cross-checks | Standard practice | |
| 3 | Observation quality control before assimilation | Standard practice | A chi-square test caught about 3% [7] |
| 1-3, 6 | Conformal error bands with solver fallback | Tested | Clean data only |
| 4 | Signed manifests binding input, parameters, solver version and output | Proposed | [11] |
| 5 | Physics configuration as reviewed, pinned code | Standard practice | |
| 5 | Residual sweep across parameter values | Tested | PINNs only |
| 6 | Acceptance tests on the decision quantity | Proposed | |
| 7 | Rate limits, query monitoring, reduced output precision | Standard practice | Untested against neural operator extraction |
| 8 | Validate grid and units; filter before downsampling | Standard practice | |
| 9 | Horizon limits, drift monitoring, correction with observations | Standard practice | |

### Check close calls against an independent solver

The classical solver is the strongest control against every inference-time attack. Run a random sample of live inputs through it, plus every input whose prediction sits near a threshold. Conformal prediction puts a calibrated error band around each prediction [12, 14], and any case whose band straddles the threshold should go to the solver. The guarantee assumes new inputs resemble the calibration data, so pair it with anomaly checks.

### Protect the data and physics as you protect code

Attacks 4 and 5 pass physics checks, so the defence has to sit upstream. Bind each training pair to its parameters, grid, solver version and hashes, sign the record and verify it when the data loads. Regenerate a random sample of labels with the solver. For PINNs, a sweep of the trained model's residual across parameter values recovered the true training parameter in about 31 forward passes [13].

### Harden the model itself

Adding training data where DE attacks found weak points, plus a learnable bottleneck in front of the model, cut combined error on a viscous Burgers benchmark from 15.42% to 2.04%, more than seven times lower [20]. StablePDENet trains against a physics-based PGD adversary [6]. Designs with a fixed output basis, such as POD-DeepONet, also limit how far any input change can move the answer.

### Test the decision, not the average

Clean accuracy is a poor guide to robustness [21]. Acceptance tests should score the quantity that drives the decision, near its threshold, under structured changes to the input. In the experiment above, a 2% field-error test would have passed a model that misses the alarm.

### Monitor in operation

Authenticate sensor feeds and cross-check redundant sensors, since sparse attacks rely on a handful of compromised channels. Keep observation quality control in place, but do not rely on it alone. Limit and log API queries, enforce the validated forecast horizon, and correct long rollouts with trusted observations.

## Conclusion

Engineers trust neural operators because they are fast and accurate on average. The alarm that never fired shows the gap in that trust: a 1.41% field error and a wrong decision. Published attacks show the same gap at larger scale, from three tampered reactor sensors to a backdoor that returns the wrong physics on cue.

The most useful question for any team is what the model discards before it makes a decision, and which independent result it is checked against. MITRE ATLAS and OWASP describe the mechanisms but not the physics, so that layer has to be added to every threat model. Three actions follow:

1. Check every decision near a threshold against a classical solver.
2. Sign and verify training data and physics configuration together, not file by file.
3. Add neural operator attack cases to every AI red team engagement, and accept a model on its decision quantity under attack, never on average error alone.

## Sources

1. Adesoji, A. D. and Chen, P.-Y. (2022). [Evaluating the Adversarial Robustness for Fourier Neural Operators](https://arxiv.org/abs/2204.04259). ICLR 2022 Workshop on Socially Responsible Machine Learning.
2. Arif, H., Chen, P.-Y., Gittens, A., Diffenderfer, J. and Kailkhura, B. (2025). [Forecasting Fails: Unveiling Evasion Attacks in Weather Prediction Models](https://arxiv.org/abs/2512.08832). arXiv preprint.
3. Bartolucci, F., de Bézenac, E., Raonic, B., Molinaro, R., Mishra, S. and Alaifari, R. (2023). [Representation Equivalent Neural Operators: a Framework for Alias-free Operator Learning](https://proceedings.neurips.cc/paper_files/paper/2023/hash/dc35c593e61f6df62db541b976d09dcf-Abstract-Conference.html). NeurIPS 2023.
4. Chen, J.-N., Cao, X.-Y. and Zhang, J.-J. (2026). [Adversarial vulnerability of machine-learning surrogates for computational fluid dynamics](https://journals.aps.org/prresearch/abstract/10.1103/n5kp-jjcp). Physical Review Research 8, 033002.
5. Deng, Y., Santos, F., Tan, P.-N. and Luo, L. (2025, revised 2026). [Adversarial Attacks on Downstream Weather Forecasting Models: Application to Tropical Cyclone Trajectory Prediction](https://arxiv.org/abs/2510.10140). arXiv preprint.
6. Huang, C., Ma, C., Wang, K. and Xiang, Y. (2026). [StablePDENet: Enhancing Stability of Operator Learning for Solving Differential Equations](https://arxiv.org/abs/2601.06472). arXiv preprint.
7. Imgrund, E., Eisenhofer, T. and Rieck, K. (2025). [Adversarial Observations in Weather Forecasting](https://arxiv.org/abs/2504.15942). arXiv preprint.
8. Kovachki, N. et al. (2023). [Neural Operator: Learning Maps Between Function Spaces With Applications to PDEs](https://www.jmlr.org/papers/v24/21-1524.html). Journal of Machine Learning Research 24.
9. Li, Z. et al. (2021). [Fourier Neural Operator for Parametric Partial Differential Equations](https://arxiv.org/abs/2010.08895). ICLR 2021.
10. Lippe, P., Veeling, B., Perdikaris, P., Turner, R. and Brandstetter, J. (2023). [PDE-Refiner: Achieving Accurate Long Rollouts with Neural PDE Solvers](https://proceedings.neurips.cc/paper_files/paper/2023/hash/d529b943af3dba734f8a7d49efcb6d09-Abstract-Conference.html). NeurIPS 2023.
11. Liu, F. and Liang, H. (2026). [Wrong-Physics Backdoors in Neural PDE Operators](https://arxiv.org/abs/2608.20439). arXiv preprint.
12. Ma, Z., Azizzadenesheli, K. and Anandkumar, A. (2024). [Calibrated Uncertainty Quantification for Operator Learning via Conformal Prediction](https://arxiv.org/abs/2402.01960). arXiv preprint.
13. McShannon, D. and Dietrich, N. (2026). [Silent Failures in Physics-Informed Neural Networks: Parameter Poisoning and the Limits of Loss-Based Validation](https://arxiv.org/abs/2606.25151). arXiv preprint.
14. Millard, D., Lindemann, L. and Baheri, A. (2025). [Split Conformal Prediction in the Function Space with Neural Operators](https://arxiv.org/abs/2509.04623). arXiv preprint.
15. MITRE (2026). [ATLAS data, release 2026.11](https://github.com/mitre-atlas/atlas-data). Released 27 November 2026.
16. Oksuz, A. C., Halimi, A. and Ayday, E. (2026). [LoMime: Query-Efficient Membership Inference using Model Extraction in Label-Only Settings](https://arxiv.org/abs/2602.18934). arXiv preprint.
17. OWASP. [Machine Learning Security Top 10](https://owasp.org/www-project-machine-learning-security-top-10/). Draft, 2023 identifiers.
18. OWASP. [Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/). Published November 2024.
19. Roy, S., Kobayashi, K., Chakraborty, S., Rizwan-uddin and Alam, S. B. (2026). [Adversarial Vulnerabilities in Neural Operator Digital Twins: Gradient-Free Attacks on Nuclear Thermal-Hydraulic Surrogates](https://arxiv.org/abs/2603.22525). arXiv preprint.
20. Roy, S., Chakraborty, S. and Alam, S. B. (2026). [Beyond Uniform Sampling: Synergistic Active Learning and Input Denoising for Robust Neural Operators](https://arxiv.org/abs/2604.13316). arXiv preprint.
21. Shikhman, L. (2026). [Diagnosing Failure Modes of Neural Operators Across Diverse PDE Families](https://arxiv.org/abs/2601.11428). arXiv preprint.
22. Sun, Y. (2025, revised 2026). [Solver-Integrated Adversarial Attacking and Training of Neural Operators](https://arxiv.org/abs/2510.18989). arXiv preprint.
