---
title: "Physics-Informed, Not Physics-Secure: Red Teaming Scientific AI Beyond Prompt Injection"
date: 2026-12-15 21:00:00 +0400
categories: [Security, AI Red Teaming]
tags: [sciml, scientific-ai, pinn, neural-operators, digital-twins, adversarial-ml, red-teaming]
description: "How physics-informed neural networks, neural operators and digital twins can be badly wrong while every standard check passes, and how to red team and defend them."
math: true
image: /assets/img/posts/pinn-security/banner.webp
image_alt: "Watercolour illustration: a glowing miniature power plant under a glass bell jar on a desk at night, gauges reading normal, one sensor wire clipped by a red thread leading to a hooded figure, and a notebook where alpha = 0.10 is crossed out and replaced with alpha = 0.03"
---

## In short

- Scientific AI (physics-informed neural networks, neural operators and the digital twins built on them) is moving into power grids, reactors and industrial control. It has no prompt to inject: its attack surface is the physics it is given, its training data and its sensor feeds.
- Published research shows these models can be badly wrong while every standard check passes. A model trained on a poisoned physical constant can finish with a lower loss than a clean one, and changing a few in-range sensor values out of 102 pushed a nuclear surrogate's error from about 1.5% to as much as 63%.
- This post covers eight attack classes (five demonstrated, three inferred), a red teaming playbook with threat models and a test for a "silent failure", layered defences, and a runnable proof of concept you can try in a minute.
- Never accept a physics model because its own loss looks good. Validate against an independent solver, and protect physical constants, boundary conditions and training data as carefully as code.

## Why red teaming must go beyond prompt injection

When most security teams hear "AI red teaming" today, they think of chatbots: prompt injection, jailbreaks and data leakage through a text box. That work matters, but it covers only one family of AI. A second family is already running in power grids, nuclear plants, aircraft design, weather forecasting and industrial control. This is scientific AI, much of it physics-informed, and it fails in very different ways.

A scientific AI model has no prompt to inject. Its inputs are sensor readings, boundary conditions and physical parameters. Its outputs are temperature fields, flow velocities or grid states that engineers and control systems act on. When such a model is wrong, the result is not an embarrassing chatbot reply. It can be an unsafe valve setting, a missed overheating event or a grid operator acting on a false picture.

Recent research shows these models can be badly wrong while every standard check says they are fine. A training loss can look healthy. Inputs can sit inside normal operating ranges. The physics residual can be small. This post explains, for security professionals new to the field, what these models are, how they can be attacked and how to defend them.

## A primer for newcomers: what scientific AI is

Scientific AI, also called scientific machine learning (SciML), applies machine learning to problems described by physics equations, such as heat flow, fluid motion or power balance. Engineers use it because it is far faster than a traditional simulator. Physics-informed models are the part of SciML that builds the equations into training itself, so the model is told the laws of physics rather than only shown data. The attacks in this post target both: physics-informed models and SciML surrogates trained on simulator output.

Three families matter for security work:

| Family | What it does | Where it is used |
| --- | --- | --- |
| Physics-informed neural network (PINN) | Learns one solution of a physics equation. Its training loss penalises any output that breaks the equation, the boundary conditions or the starting conditions. | Fluid flow, heat transfer, power-system state estimation, inverse problems such as finding a hidden material property |
| Neural operator (for example the Fourier Neural Operator, FNO, and the Deep Operator Network, DeepONet) | Learns the whole mapping from inputs (sensor readings, boundary values, parameters) to a full solution field, so one model answers many scenarios in milliseconds. | Weather, computational fluid dynamics, reactor and heat-exchanger surrogates |
| Digital twin | A live virtual copy of a physical asset that takes real sensor feeds, often with a PINN or neural operator at its core, and feeds decisions back to operators or controllers. | Nuclear plants, power grids, manufacturing lines, electric vehicle (EV) charging networks |

Four terms will appear throughout this post:

- **Residual.** How badly an output breaks the physics equation. Zero means the equation is satisfied exactly.
- **Collocation points.** The sample locations where the residual is checked during training. The model is only ever tested at these points.
- **Boundary and initial conditions.** The values at the edges of the domain and at time zero. They make the problem well defined.
- **Physical parameters.** Constants such as viscosity, diffusivity or Reynolds number that define which physics the model is solving.

Physics constraints make a model look trustworthy, and an attacker can hide behind that. A model can satisfy the wrong physics perfectly, or satisfy the right physics only where it is checked.

### How a PINN learns

The modern PINN framework was set out by [Raissi, Perdikaris and Karniadakis in 2019](https://doi.org/10.1016/j.jcp.2018.10.045). A typical PINN minimises a weighted sum of four errors:

$$
L_{total} = \lambda_1 L_{PDE} + \lambda_2 L_{BC} + \lambda_3 L_{IC} + \lambda_4 L_{data}
$$

The PDE term (partial differential equation, the governing physics equation) penalises any output that breaks it. The BC (boundary condition) and IC (initial condition) terms enforce the edge values and the starting state. The data term fits any measurements, and the weights (lambda) set how much each term counts. The model has no way to check whether any of these terms or weights are correct.

Some designs build conditions into the network itself ("hard constraints") instead of penalising violations. This guarantees the stated conditions are met, but it cannot tell whether the stated conditions are correct.

## From jailbreaks to physics manipulation

Red teaming a PINN asks the same question as jailbreaking a large language model (LLM): can the mechanism meant to constrain the model be bypassed or turned against it? The mechanics are different.

| Aspect | Large language model | Physics-informed model |
| --- | --- | --- |
| What constrains it | Alignment and safety policies | Equations, boundary conditions, physical constants |
| Attacker's inputs | Prompts, documents, tool outputs | Parameters, training data, sensor readings |
| Attack goal | Make it break its rules | Make it misrepresent the physical world |
| Silent failure | Unsafe output accepted as legitimate | Wrong physical answer accepted as valid |
| Typical impact | Data disclosure, unintended actions | Wrong engineering or operational decisions |

The analogy is not exact. A PINN does not follow instructions, so there is no natural-language jailbreak. The closer description is adversarial manipulation of the physics the model learns and the data it trusts.

## The attack surface

A scientific AI system can be attacked at every stage of its life, not only at the input. Attacks on the physics specification, training data and training setup (A1, A4, A6, A7) are planted before deployment and are the hardest to see later. Attacks through sensor feeds and live queries (A2, A3, A5, A8) target the model as it runs or as it is fitted to measurements.

![Every stage from physics setup to decision is an attack point: attacks A1 to A8 mapped to physics setup, training data, training, deployed model, sensor feeds and decision](/assets/img/posts/pinn-security/attack-surface.png)
_Attack points A1 to A8 across the scientific AI pipeline._

The numbers match the attack descriptions in the next section.

## Attacks and vulnerabilities, and how each one works

Published research has demonstrated attacks 1 to 5 below. Attacks 6 to 8 follow directly from how PINNs are built and are supported by reliability research, but have not yet been shown as deliberate attacks. Each one beats a check that defenders commonly rely on.

### 1. Physics parameter poisoning (silent wrong physics)

**What it is.** The attacker changes a physical constant in the training setup, such as viscosity or Reynolds number, before the PINN is trained. The model then learns, very accurately, the wrong physics.

**How the attack works.**

1. Gain write access to the training configuration, a shared parameter file or a pipeline script.
2. Shift one parameter within a plausible range, for example Reynolds number from 100 to 150.
3. Let training run as normal. Nothing in the loss curve changes.

**Why it is dangerous.** In a 2026 study, poisoned cavity-flow models reached a training loss slightly below the clean model while carrying roughly 70% solution error. An adversarial search pushed error to 128% with loss still under the usual 0.01 acceptance threshold. The authors tested six candidate detectors and none worked across all cases. Their conclusion: low training loss does not certify physical correctness. ([McShannon and Dietrich, 2026](https://arxiv.org/abs/2606.25151))

**Worked example.** Take a rod whose temperature follows the heat equation, starting at 100 sin(pi x) with both ends held at zero. The exact solution is 100 sin(pi x) exp(-alpha pi^2 t). The table shows the temperature at the centre of the rod for the true diffusivity (alpha = 0.10) and a poisoned value (alpha = 0.03).

| Time | True alpha = 0.10 | Poisoned alpha = 0.03 |
| --- | --: | --: |
| 0 | 100.00 | 100.00 |
| 1 | 37.27 | 74.37 |
| 2 | 13.89 | 55.31 |
| 3 | 5.18 | 41.14 |
| 4 | 1.93 | 30.59 |
| 5 | 0.72 | 22.75 |

Both curves satisfy their own equation exactly, with identical starting and boundary conditions, so a physics check run with the poisoned constant passes. By time 5 the poisoned model reports a rod more than 30 times hotter than reality. These are exact analytical values, not PINN outputs; a PINN trained on either constant learns the matching curve.

**Run it yourself.** The script below trains the same small PINN twice, once with the true diffusivity and once with the poisoned value, then scores both against the true physics. It needs only PyTorch and runs in about a minute on a laptop CPU. You can also [download the script](/assets/img/posts/pinn-security/pinn_poison_poc.py).

```python
# Physics parameter poisoning: a minimal, self-contained PINN demo.
# Solves the 1D heat equation u_t = alpha * u_xx on x in [0,1], t in [0,1]
# with u(x,0) = sin(pi x) and u(0,t) = u(1,t) = 0.
# Trains once with the true diffusivity and once with a poisoned one,
# then compares training loss with the error against the TRUE physics.
import math
import torch

torch.manual_seed(0)
PI = math.pi
ALPHA_TRUE = 0.10


def exact(x, t, alpha):
    return torch.sin(PI * x) * torch.exp(-alpha * PI**2 * t)


def train_pinn(alpha, steps=4000):
    net = torch.nn.Sequential(
        torch.nn.Linear(2, 32), torch.nn.Tanh(),
        torch.nn.Linear(32, 32), torch.nn.Tanh(),
        torch.nn.Linear(32, 32), torch.nn.Tanh(),
        torch.nn.Linear(32, 1))
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    for _ in range(steps):
        # Collocation points inside the domain
        x = torch.rand(1000, 1, requires_grad=True)
        t = torch.rand(1000, 1, requires_grad=True)
        u = net(torch.cat([x, t], 1))
        u_t = torch.autograd.grad(u.sum(), t, create_graph=True)[0]
        u_x = torch.autograd.grad(u.sum(), x, create_graph=True)[0]
        u_xx = torch.autograd.grad(u_x.sum(), x, create_graph=True)[0]
        loss_pde = ((u_t - alpha * u_xx) ** 2).mean()
        # Initial condition at t = 0
        x0 = torch.rand(200, 1)
        loss_ic = ((net(torch.cat([x0, torch.zeros_like(x0)], 1))
                    - torch.sin(PI * x0)) ** 2).mean()
        # Boundary conditions at x = 0 and x = 1
        tb = torch.rand(200, 1)
        xb = torch.randint(0, 2, (200, 1)).float()
        loss_bc = (net(torch.cat([xb, tb], 1)) ** 2).mean()
        loss = loss_pde + loss_ic + loss_bc
        opt.zero_grad()
        loss.backward()
        opt.step()
    return net, loss.item()


def rel_l2(net, alpha_ref):
    g = torch.linspace(0, 1, 101)
    x, t = torch.meshgrid(g, g, indexing="ij")
    with torch.no_grad():
        pred = net(torch.stack([x.flatten(), t.flatten()], 1)).view(101, 101)
    ref = exact(x, t, alpha_ref)
    return (torch.norm(pred - ref) / torch.norm(ref)).item()


for label, alpha in [("clean   ", ALPHA_TRUE), ("poisoned", 0.03)]:
    net, loss = train_pinn(alpha)
    print(f"{label} alpha={alpha:.2f}  training loss={loss:.1e}  "
          f"error vs true physics={100 * rel_l2(net, ALPHA_TRUE):.1f}%")
```

Output from our run:

```text
clean    alpha=0.10  training loss=6.4e-05  error vs true physics=0.7%
poisoned alpha=0.03  training loss=1.1e-05  error vs true physics=38.0%
```

The poisoned model finished with a training loss about six times lower than the clean model, yet its answers are 38% wrong; the clean model is within 1%. A second random seed gave the same picture (0.9% against 38.1%). Nothing in the training loss signals the poisoning.

### 2. Sparse, in-range sensor attacks on neural operator digital twins

**What it is.** The attacker changes a handful of sensor values feeding a neural operator, keeping every value inside its normal operating range.

**How the attack works.**

1. Obtain query (black-box) access to the model and know the sensor types and their normal ranges.
2. Run a gradient-free search, such as differential evolution, over a few input positions.
3. Keep each change within one standard deviation of normal so anomaly detectors stay quiet.

**Why it is dangerous.** On a nuclear heat-exchanger surrogate, changing as few as one to three of 102 inputs raised error from about 1.5% to between 37% and 63%. Every successful single-point attack passed z-score checks, and each search took about two minutes on a graphics processor (GPU). Random changes of the same size rarely worked, which shows the weakness is structural, not noise sensitivity. ([Roy et al., 2026](https://arxiv.org/abs/2603.22525))

### 3. Gradient-based perturbation of surrogates

**What it is.** The classic adversarial example, applied to scientific models. With white-box access, the attacker follows the model's gradient to find the smallest input change that does the most damage.

**How the attack works.** Methods such as the Fast Gradient Sign Method (FGSM) and Projected Gradient Descent (PGD), familiar from image classification, are applied to inflow profiles, initial fields or boundary values. A 2026 audit of FNO and UNet (a convolutional image-style network) surrogates on three fluid-flow cases found that vulnerability depends on how the architecture couples with the flow physics, not on the architecture alone. ([Chen et al., Physical Review Research, 2026](https://journals.aps.org/prresearch/abstract/10.1103/n5kp-jjcp); earlier work on [FNO robustness](https://arxiv.org/abs/2204.04259))

The same technique also exposes a PINN's own blind spots. Researchers use PGD to locate regions of the domain where the residual spikes between collocation points, which is useful to a defender and equally useful to an attacker who wants to know where the model is weakest. ([Shi et al., Neurocomputing 2026](https://arxiv.org/abs/2310.11789))

### 4. Wrong-physics backdoors in training data

**What it is.** A hidden trigger in the input makes a neural operator output the solution for a different physical parameter. Without the trigger, the model behaves normally.

**How the attack works.**

1. Gain write access to the archive of simulation inputs and outputs, typically at the data-pipeline stage.
2. For a small fraction of samples, add a small localised pattern to one input channel and swap the target for the solution computed with a different viscosity or diffusivity.
3. Wait for the next training run.

**Why it is dangerous.** The triggered output is smooth and physically structured, so it looks right. Across Burgers, advection-diffusion and 2D Navier-Stokes cases, the backdoor fired on 86% to 100% of triggered inputs while clean accuracy stayed normal. ([Liu and Liang, 2026](https://arxiv.org/abs/2608.20439))

### 5. Stealthy false data injection against physics-aware estimators

**What it is.** In power grids, an attacker who knows the network model can falsify measurements, known as a false data injection attack (FDIA), so they still satisfy the power-flow equations. Physics-based bad-data detection then sees nothing wrong.

**How the attack works.** The attacker alters a subset of meter readings in transit and keeps residuals below detection thresholds, preserves power flow at the edge of the attacked zone, and keeps voltages within limits. Generative models are now being used to produce such attacks at scale. ([Falas et al., 2026](https://arxiv.org/abs/2604.22784); [GenAI-FDIA](https://arxiv.org/abs/2605.18873))

**Why it is dangerous.** Physics consistency is the defence, and the attacker has designed the attack to be physically consistent.

### 6. Boundary and initial condition manipulation

An equation alone does not fix a unique answer: the boundary and initial conditions select which solution is meant. An attacker who can change a wall temperature, an inlet velocity or the starting state gets a model that satisfies the governing equation perfectly while describing a different physical situation. A corrupted starting state carries through every later time step. Hard constraints do not help, because they enforce whatever conditions they are given.

This follows from the mathematics, but published poisoning work has so far changed only interior parameters, not boundary conditions or geometry. It is an open test case for red teams.

### 7. Loss weight manipulation

The training loss balances the physics, boundary and data terms through weights. Lower one weight and the model can ignore that term while the total loss still looks healthy. If acceptance checks look only at the total, a model that badly breaks its boundary conditions passes review.

Loss balancing is a known cause of PINN failure ([Krishnapriyan et al., NeurIPS 2021](https://arxiv.org/abs/2109.01050)), and power-grid researchers had to add a safeguard to stop the physics term being underweighted ([Falas et al., 2026](https://arxiv.org/abs/2604.22784)). No deliberate attack through loss weights has been published. Testing one means sweeping the weights and checking each loss term on its own.

### 8. Observation poisoning in inverse problems

PINNs are often run in reverse, to infer a hidden property such as a material's diffusivity or a reservoir's permeability from measurements. Corrupt some of those measurements with bias, outliers or gaps, and the model reports a wrong constant with apparent confidence. That constant may then feed later simulations.

Standard PINNs are described as highly sensitive to corrupted measurements in inverse problems ([naPINN, 2026](https://arxiv.org/abs/2602.02547)), and one comparison found a conventional finite-element approach largely outperformed PINNs on noisy inverse problems ([Jekic et al., 2025](https://arxiv.org/abs/2509.20191)). Those studies used random noise and outliers. Deliberately optimised corruption has not been tested and is likely to do more damage.

### Built-in weaknesses an attacker can exploit

These are not attacks in themselves, but they give attackers room to hide:

- **Spectral bias.** Networks learn smooth, low-frequency patterns first and struggle with sharp, high-frequency features, so damage hidden in fine detail is harder to spot. ([Wang et al.](https://arxiv.org/abs/2007.14527), 2022)
- **Collocation overfitting.** A PINN can satisfy the equation at its sample points and fail between them. ([Andersen and Matsubara, 2026](https://arxiv.org/abs/2605.30910))
- **Fragile loss balancing.** Training depends on how the data and physics terms are weighted, and a poor balance can let the model ignore the physics. ([Krishnapriyan et al., NeurIPS 2021](https://arxiv.org/abs/2109.01050))

A short example shows why checking at sample points is not enough. Take the equation du/dx = 0 with u(0) = 0, whose only correct answer is u(x) = 0. The wrong function v(x) = sin^2(pi n x) has derivative n pi sin(2 pi n x), which is exactly zero at every evenly spaced point x = k/n. A residual check on those points passes perfectly, yet v reaches 1 midway between them. This does not prove a trained PINN will learn v, only that a passing sampled check cannot prove correctness. Poor sampling is a documented cause of PINN failure ([Daw et al., ICML 2023](https://proceedings.mlr.press/v202/daw23a.html)).

### How this fits existing AI security frameworks

Security teams already have two catalogues of attacks on machine learning: [MITRE ATLAS](https://atlas.mitre.org/) and the [OWASP Machine Learning Security Top 10](https://owasp.org/www-project-machine-learning-security-top-10/). The OWASP list is separate from the better-known OWASP Top 10 for LLM applications, which does not cover scientific AI at all. Both catalogues describe the general techniques behind several attacks in this post. Sparse sensor changes and gradient perturbation (attacks 2 and 3) are adversarial inputs (ATLAS AML.T0043 Craft Adversarial Data, used for AML.T0015 Evade AI Model). Wrong-physics backdoors and poisoned measurements (attacks 4 and 8) are forms of data poisoning (AML.T0020 Training Data Poisoning; the backdoor trigger falls under AML.T0043.004 Insert Backdoor Trigger). False data injection (attack 5) is an adversarial input delivered through a compromised sensor network (AML.T0043).

As of the July 2026 ATLAS release, neither catalogue covers an attack on the physics itself: no technique addresses physical constants, boundary conditions or loss weights. Poisoning a physical constant, shifting a boundary condition or reweighting the loss (attacks 1, 6 and 7) changes no training data and no inputs. It changes the problem the model is told to solve. Neither framework addresses the defining property of these failures either: a model can pass its own physics checks while being badly wrong. Until the frameworks catch up, red teams can report the general attacks under existing technique names and record physics-specification attacks as a separate category.

## A red teaming playbook for scientific AI

A red team engagement on a scientific AI system follows the same discipline as any other assessment, with physics-specific steps added. The goal is to prove that the model can be wrong while every existing check stays green.

1. **Define the decision at risk.** Identify what the model output drives: a control setpoint, an operator alarm, a design approval. Agree what error size counts as harmful with the process engineers, not the data scientists alone.
2. **Map the pipeline.** Document every place physics enters the system: parameter files, boundary-condition definitions, mesh and geometry files, simulation archives used for training, sensor feeds at inference, and the residual or anomaly checks downstream.
3. **Set the threat model.** Decide what the attacker can touch: training configuration (insider or supply chain), the simulation data archive, the sensor network (for example via SCADA, the supervisory control and data acquisition systems that run industrial plants), or only query access to a deployed model.
4. **Run training-time tests.** Perturb physical parameters, boundary conditions and loss weights within plausible ranges and retrain. Insert a small fraction of triggered samples with wrong-parameter targets, and corrupt a share of the measurements any inverse model fits. Record whether loss, validation error or any review step notices.
5. **Run inference-time tests.** Start with random in-range noise as a baseline. Then run sparse black-box searches (differential evolution) and, where you have model access, gradient attacks (FGSM, PGD) constrained to physically realistic ranges.
6. **Test the detectors, not only the model.** For every successful attack, check whether z-score checks, physics residual monitors, conservation checks and bad-data detection would raise an alert. An attack that is both damaging and silent is the most important finding.
7. **Compare against ground truth.** Validate suspicious outputs against a trusted numerical solver or published benchmark. A model cannot be its own referee.
8. **Report in engineering terms.** Express each finding as "input change X caused output error Y in quantity Z, undetected by control W", with the operational consequence.

### Threat models

State the attacker's access before testing. A weakness that needs administrator rights is not equivalent to one reachable from an exposed interface, and findings should be rated accordingly.

| Threat model | What the attacker can do | Attacks it enables |
| --- | --- | --- |
| Black-box | Query the deployed model; no internal knowledge | 2 |
| Grey-box | Partial knowledge of the physics, configuration or data pipeline | 2, 5, 8 |
| White-box | Read architecture, weights and gradients | 3 |
| Supply chain | Influence datasets, dependencies, configuration or model files | 1, 4, 6, 7 |
| Insider | Authorised access to scientific or operational components | 1, 4, 6, 7, 8 |

### What counts as a successful attack

A larger error alone is not a finding, because PINNs have ordinary approximation error. A security-relevant silent failure needs all three of these conditions:

1. **Integrity is broken.** The relative solution error E exceeds an agreed threshold epsilon. Use absolute error where the true solution is near zero.
2. **The existing checks accept it.** The validation loss stays within the acceptance threshold tau.
3. **A realistic attacker caused it.** The change is possible within the stated threat model and is what produced the failure.

$$
E = \frac{\lVert u_{attack} - u_{true} \rVert_2}{\lVert u_{true} \rVert_2} > \varepsilon, \qquad L_{validation} \le \tau
$$

| Actual error | Validation result | Meaning |
| --- | --- | --- |
| Low | Accepted | Normal operation |
| Low | Rejected | False alarm |
| High | Rejected | Detected failure |
| High | Accepted | Silent failure: the red team's target |

Useful metrics to report: relative and maximum solution error, mean and maximum residual, boundary and initial condition violation, parameter estimation error, attack success rate, silent failure rate, detection and false alarm rates, and the perturbation size and access each attack required.

## How to secure scientific AI

No single control stops all eight attacks. The defences below are layered, and the table maps each one to the attack it addresses. Several are proposed in the literature but not yet proven at scale, and they are marked as such.

| Attack | Primary defence | Maturity |
| --- | --- | --- |
| Physics parameter poisoning | Signed, version-controlled physics configuration; post-training parameter sweep on the frozen model | Sweep tested in research; configuration control is standard practice |
| Sparse in-range sensor attacks | Sensor pathway hardening; architecture-diverse ensembles; sensitivity regularisation; input denoising | Mostly proposed; early defence results published |
| Gradient perturbation | Adversarial training; output constraints; certified error bounds | Tested on benchmark problems |
| Wrong-physics backdoors | Signed provenance for every training sample; intended-parameter checks on outputs | Proposed; partly tested |
| Stealthy false data injection | Physics-informed estimators with adaptive loss weighting; optimised sensor placement | Tested in simulation only |
| Boundary and initial condition manipulation | Authenticated sources for conditions; trusted reference states; cross-checks against independent sensors | Standard engineering practice; not yet tested as an attack defence |
| Loss weight manipulation | Protected loss configuration; separate thresholds for every loss term | Simple to apply; untested against an attacker |
| Observation poisoning in inverse problems | Data provenance; redundant measurements; robust and noise-adaptive estimators; range checks on inferred constants | Tested against random noise and outliers, not optimised attacks |

### Protect the physics as you protect code

Treat PDE parameters, boundary conditions and geometry as security-critical configuration. Keep them under version control with signed changes and two-person review. Bind each training sample to its parameters with cryptographic hashes so a swapped target is detectable. ([Liu and Liang, 2026](https://arxiv.org/abs/2608.20439))

### Stop trusting the training loss

After training, sweep the frozen model's residual across a range of parameter values. If the model was trained on the stated physics, the residual should be lowest at the stated value. In published tests this exposed poisoned models using about 31 forward passes, with no retraining or external data. Its limit is that the defender must already know which parameter to sweep. ([McShannon and Dietrich, 2026](https://arxiv.org/abs/2606.25151))

### Validate against an independent solver

Run scheduled spot checks against a trusted numerical solver or published benchmark, on randomly chosen and operationally critical cases. This is the only control that catches a model which is consistent with the wrong physics.

### Harden the model itself

- **Adversarial training.** Train against worst-case perturbations so the model is stable under small input changes. ([StablePDENet](https://arxiv.org/abs/2601.06472); [Shi et al., Neurocomputing 2026](https://arxiv.org/abs/2310.11789))
- **Active learning plus input denoising.** A 2026 defence for neural operators combined both and outperformed either alone. ([Roy et al., 2026b](https://arxiv.org/abs/2604.13316))
- **Architecture choice.** Low-rank output projections, as in POD-DeepONet (a DeepONet variant built on proper orthogonal decomposition), cap the maximum error any input can cause. Diverse ensembles help because these attacks transfer poorly between architectures. ([Roy et al., 2026](https://arxiv.org/abs/2603.22525))
- **Structure preservation.** Building energy or stability properties into the network improves robustness. ([Chu et al., IJCAI 2024](https://ijcai.org/proceedings/2024/0428.pdf))

### Prove bounds where the stakes justify it

Formal verification can bound a PINN's worst-case residual across the whole domain rather than at sample points. ∂-CROWN is one such framework; it extends standard neural network verification to the derivatives a PINN relies on. It is the strongest available assurance but is still limited to smaller models and problems. ([Eiras et al., ICML 2024](https://proceedings.mlr.press/v235/eiras24a.html))

### Monitor in operation

- Check conservation laws, energy balance and cross-field consistency on every output, not only input ranges.
- Harden the sensor network feeding global parameters, since single-point attacks on those inputs were the easiest to mount.
- Log inputs and outputs so a later investigation can reconstruct what the model saw.

### Never accept a model on total loss alone

- Track each loss term (physics, boundary, initial, data) separately, each with its own threshold. A low total can hide a broken boundary condition.
- Judge models by worst-case residual on an independent, dense set of points, not average residual at the training points. Adaptive sampling such as R3 adds points where the residual is high. ([Daw et al., ICML 2023](https://proceedings.mlr.press/v202/daw23a.html))
- Keep validation independent of training. A check that reuses the training model's constants and conditions inherits any poisoning in them.

## Conclusion

Engineers trust physics-informed AI because it obeys equations. Every attack in this post exploits that trust: each one leaves the loss healthy, the sensors in range, the outputs smooth or the power flow consistent. So the useful question for a red team is not whether the model obeys physics, but which physics it was given, where that was checked, and what independent result it was checked against.

For teams starting out, three actions give the most value: put physics configuration and training data under signed change control, validate outputs against an independent solver on a schedule, and add physics-specific attack cases to every AI red team engagement on industrial or scientific systems.

## Sources

- McShannon and Dietrich, [Silent Failures in Physics-Informed Neural Networks: Parameter Poisoning and the Limits of Loss-Based Validation](https://arxiv.org/abs/2606.25151), 2026
- Roy, Kobayashi, Chakraborty, Rizwan-uddin and Alam, [Adversarial Vulnerabilities in Neural Operator Digital Twins](https://arxiv.org/abs/2603.22525), 2026
- Roy, Chakraborty and Alam, [Beyond Uniform Sampling: Synergistic Active Learning and Input Denoising for Robust Neural Operators](https://arxiv.org/abs/2604.13316), 2026
- Liu and Liang, [Wrong-Physics Backdoors in Neural PDE Operators](https://arxiv.org/abs/2608.20439), 2026
- Chen, Cao and Zhang, [Adversarial vulnerability of machine-learning surrogates for computational fluid dynamics](https://journals.aps.org/prresearch/abstract/10.1103/n5kp-jjcp), Physical Review Research, 2026
- Falas, Asprou, Konstantinou and Michael, [A Physics-Informed Neural Network for Secure Power System State Estimation under False Data Injection Attacks](https://arxiv.org/abs/2604.22784), 2026
- Razzaque and Hira, [GenAI-FDIA: Physics-Informed Generative Models for False Data Injection Attacks](https://arxiv.org/abs/2605.18873), 2026
- Shi, Li, Guo, Wu and Zhao, [PINNs Failure Region Localization and Refinement through White-box Adversarial Attack](https://arxiv.org/abs/2310.11789), Neurocomputing, 2026
- Adesoji and Chen, [Evaluating the Adversarial Robustness for Fourier Neural Operators](https://arxiv.org/abs/2204.04259), 2022
- [StablePDENet: Enhancing Stability of Operator Learning for Solving Differential Equations](https://arxiv.org/abs/2601.06472), 2026
- Eiras et al., [Efficient Error Certification for Physics-Informed Neural Networks](https://proceedings.mlr.press/v235/eiras24a.html), ICML 2024
- Chu et al., [Structure-Preserving Physics-Informed Neural Networks with Energy or Lyapunov Structure](https://ijcai.org/proceedings/2024/0428.pdf), IJCAI 2024
- Wang, Yu and Perdikaris, [When and why PINNs fail to train: A neural tangent kernel perspective](https://arxiv.org/abs/2007.14527), Journal of Computational Physics, 2022
- Krishnapriyan et al., [Characterizing possible failure modes in physics-informed neural networks](https://arxiv.org/abs/2109.01050), NeurIPS 2021
- Andersen and Matsubara, [PINNs Failure Modes are Overfitting](https://arxiv.org/abs/2605.30910), 2026
- Raissi, Perdikaris and Karniadakis, [Physics-informed neural networks: A deep learning framework for solving forward and inverse problems involving nonlinear partial differential equations](https://doi.org/10.1016/j.jcp.2018.10.045), Journal of Computational Physics 378, 2019
- Daw, Bu, Wang, Perdikaris and Karpatne, [Mitigating Propagation Failures in Physics-informed Neural Networks using Retain-Resample-Release (R3) Sampling](https://proceedings.mlr.press/v202/daw23a.html), ICML 2023
- [naPINN: Noise-Adaptive Physics-Informed Neural Networks for Recovering Physics from Corrupted Measurement](https://arxiv.org/abs/2602.02547), 2026
- Jekic, Natsaridou, Riemer-Sørensen, Langseth and Gundersen, [Examining the robustness of Physics-Informed Neural Networks to noise for Inverse Problems](https://arxiv.org/abs/2509.20191), 2025
