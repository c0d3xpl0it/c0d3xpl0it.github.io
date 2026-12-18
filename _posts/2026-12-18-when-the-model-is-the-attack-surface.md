---
layout: post
title: "When the Model Is the Attack Surface"
description: "A practical, scenario-driven guide to adversarial ML security assessments with ART, Foolbox, CleverHans, TextAttack, AugLy and Captum."
date: 2026-12-18 09:00:00 +0400
author: PC
categories: [ai-security]
tags: [adversarial-ml, ai-red-teaming, pentesting, art, foolbox, cleverhans, textattack, augly, captum]
image: /assets/images/aml-attack-surface/banner.webp
image_alt: "A researcher looks through a brass eyepiece into a glass sphere of glowing neural-network nodes, where a red path crosses the decision boundary."
---

A customer gives you a machine-learning model and asks: **"Can you perform a penetration test on this?"**

There is no chatbot to jailbreak. There may not even be a web interface. Instead, the model classifies documents, evaluates transactions, recognises objects, scores risks or determines whether content should be flagged.

Traditional pentesting can tell us whether the inference API has broken authentication, whether data is exposed or whether the deployment is misconfigured. But it cannot, on its own, answer a different set of questions:

- Can a small, otherwise acceptable change to an input alter the decision?
- Can someone learn something about the model's training data from its predictions?
- Can a limited prediction interface reveal too much of the model's behaviour?
- Can manipulation of training data affect the model after deployment?
- Does the model rely on features that have little to do with its intended task?

This is where **adversarial machine learning (AML)** becomes part of a security assessment. Think of the following six tools as model-level testing instruments, not vulnerability scanners.

This guide focuses exclusively on **ART, Foolbox, CleverHans, TextAttack, AugLy and Captum**. Each of the six tool sections (Tool 1 to Tool 6) follows one engagement. It explains what the tool does, sets out the customer's problem and threat model, walks through a reproducible lab, and shows how to turn the result into a defensible finding.

The labs use only public data, so you can learn the method without access to a customer's assets. Each tool section also explains what must change when you apply the method to a real system.

> **How to read this guide**
>
> - **Audience:** penetration testers, security auditors and AI red team members asked to assess a machine-learning model rather than the application around it. You should be comfortable with Python and basic ML terms such as training data, classes, loss and accuracy.
> - **Authorisation:** run these techniques only against models you own or that the customer has authorised in writing, with an agreed scope, query budget and stop conditions. Every customer-side test in this guide assumes that approval, so it is not repeated in each section.
> - **Scenarios and numbers:** the engagements are fictional. Numbers marked as illustrative show the expected format of results, not measurements.
> - **The lab:** a deliberately small, undefended model trained on public handwritten digits. A weakness in it is a teaching example, not a vulnerability. Check the code against your installed package versions.

## Six engagements at a glance

| Engagement | Customer's question | Tool | Principal evidence |
|---|---|---|---|
| Credit-risk model review | Is the decision robust, and is training-data privacy protected? | Tool 1 - ART | Bounded robustness and controlled membership evaluation |
| Document classification | How much valid input variation affects the result? | Tool 2 - Foolbox | Empirical robustness curve |
| AI supplier assurance | Does the claimed defence survive independent evaluation? | Tool 3 - CleverHans | Comparable attack baselines |
| Language classification | Does meaning-preserving variation affect classification? | Tool 4 - TextAttack | Reviewed original/modified text pairs |
| Multimedia ingestion | Does the classifier remain stable through the upload process? | Tool 5 - AugLy | Per-transformation performance |
| Model audit | Is a decision based on an irrelevant visual shortcut? | Tool 6 - Captum | Attribution and paired counterfactual evidence |

## Start with the customer's system, not the tool

A classifier may be accessible through a REST API, provided as model weights or embedded inside an application. Determine the attacker's actual access before selecting tests.

| Customer scenario | Security question | Starting tool |
|---|---|---|
| Fraud or risk scoring | Is the decision stable under valid, attacker-controlled feature variation? | ART; Captum for analysis |
| Document or image classification | Is classification robust to bounded perturbations? | Foolbox, ART, CleverHans |
| OCR or document processing | Does realistic compression, blur or resizing destroy decision quality? | AugLy; use task-specific metrics |
| NLP classification | Do meaning-preserving changes alter the classification? | TextAttack |
| Image, audio or video detector | Does performance degrade under normal content transformations? | AugLy |
| Training-data privacy | Do prediction outputs reveal record membership beyond chance? | ART |
| Proprietary model exposed for inference | Does a restricted interface reveal enough behaviour to create a useful surrogate? | ART |
| Retraining or feedback pipeline | Are untrusted samples accepted without provenance and validation? | ART in an isolated training copy |
| Any PyTorch model | Is its decision based on an irrelevant or controllable feature? | Captum |

### Access and information requirements

| Access | Available information | Relevant tools |
|---|---|---|
| White-box | Model object, architecture, gradients and preprocessing | ART, Foolbox, CleverHans, Captum; TextAttack for compatible text models |
| Grey-box | Offline model copy or partial implementation detail | Same tools on accessible components; confirm any transfer separately |
| Score-based black-box | Query access and scores/probabilities | ART compatible query attacks; TextAttack score-based recipes; AugLy |
| Label-only black-box | Final class or decision | ART decision-based techniques with compatible adapter; AugLy; compatible Foolbox decision-based interface |
| Training pipeline | Training data, training process or feedback loop in scope | ART poisoning/backdoor assessment in a sandbox |

Not every module supports every access mode or framework. A remote REST endpoint is not directly interchangeable with a differentiable PyTorch model.

### Prerequisites at a glance

| Tool | Minimum access | Frameworks | Tester skills | Data you need | Install |
|---|---|---|---|---|---|
| ART | White-box model object, or a prediction function for black-box modules | PyTorch, TensorFlow, scikit-learn, XGBoost and others | Python, ML basics, estimator wrapping | Labelled samples; known members and non-members for privacy tests | `adversarial-robustness-toolbox` |
| Foolbox | Differentiable model for gradient attacks; labels for decision-based attacks | PyTorch, TensorFlow, JAX | Perturbation norms and budgets | Labelled inputs in the model's value range | `foolbox` |
| CleverHans | White-box model | PyTorch, TensorFlow 2, JAX | Reading and adapting attack code | Labelled inputs | `cleverhans` (low maintenance; pin versions) |
| TextAttack | Model wrapper that returns class scores | Hugging Face and custom wrappers | NLP basics, semantic review | Labelled text in the target language | `textattack` (separate environment) |
| AugLy | Ability to submit content and record the decision | Framework-independent | Python basics | Labelled media the system should handle | `augly[image]`, `augly[av]` for audio and video |
| Captum | PyTorch model for gradient methods; forward function for perturbation methods | PyTorch only | Attribution methods and baseline choice | Representative inputs and a justified baseline | `captum` |

### Before the engagement

Ask for the intended business decision, model version and checksum, input schema, preprocessing contract, class mapping and thresholds, representative labelled data, inference access, and an agreed query/compute budget. For privacy testing, ask for controlled member/non-member datasets. For training tests, request a disposable copy of the pipeline.

Define allowable changes: numeric bounds, immutable fields, category constraints, semantic validity and physical feasibility. Agree on a staging environment, stop conditions, data retention, and the acceptance threshold for each business-critical test.

## Key metrics

Do not confuse ordinary model errors with adversarial success. Four measures appear in every tool section:

| Metric | Meaning |
|---|---|
| Clean accuracy | Correct predictions on unmodified samples / all samples |
| Empirical robust accuracy | Samples correct before and still correct after the attack / all samples |
| Untargeted attack success rate (ASR) | Initially correct samples that become incorrect / initially correct samples |
| Perturbation budget | Permitted change in input units, for example L-infinity epsilon on pixels scaled to [0, 1] |

Robust accuracy from an attack is empirical, not a guarantee: failing to find an adversarial example does not prove none exists. The reporting section, *From experiments to a customer report*, has the full metric set for reporting, including privacy, extraction and poisoning measures.

## A shared, reproducible laboratory

To learn the tools without needing a customer model, use scikit-learn's bundled handwritten digits dataset and a small PyTorch classifier. It contains public, low-resolution grayscale digits, not customer records. The experiments do not access any remote prediction service.

The setup below supplies the same model and test samples for ART, Foolbox, CleverHans, AugLy and Captum. TextAttack has a separate public sentiment-classification lab. PyTorch, scikit-learn and Pillow are supporting dependencies, not additional adversarial toolsets.

Every script in this guide, plus a lab README, `requirements.txt` and the TextAttack script, is in the [lab download]({{ '/assets/downloads/aml-attack-surface-labs.zip' | relative_url }}).

### Install the environment

Use Python 3.10 or 3.11 in an isolated environment. Install the packages that your specific experiment needs. Resolve compatibility and record actual versions; do not blindly upgrade an existing customer's model environment.

```bash
python -m venv .venv-aml
source .venv-aml/bin/activate
python -m pip install --upgrade pip
python -m pip install torch scikit-learn numpy pillow
python -m pip install adversarial-robustness-toolbox foolbox cleverhans captum
python -m pip install 'augly[image]'
python -m pip freeze > requirements-lock.txt
mkdir -p evidence
```

On Windows use the appropriate virtual environment activation command. AugLy may require OS-specific libmagic dependencies. Use another environment for TextAttack if dependency resolution conflicts.

### Shared file: `lab.py`

Save this code first. Every vision lab that follows imports it.

```python
import numpy as np
import torch
from torch import nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

np.random.seed(42)
torch.manual_seed(42)
torch.set_num_threads(1)

digits = load_digits()
X = (digits.images / 16.0).astype(np.float32)[:, None, :, :]
Y = digits.target.astype(np.int64)
x_train, x_test, y_train, y_test = train_test_split(
    X, Y, test_size=0.30, stratify=Y, random_state=42
)
x = torch.from_numpy(x_test)
y = torch.from_numpy(y_test)
model = nn.Sequential(
    nn.Flatten(), nn.Linear(64, 128), nn.ReLU(),
    nn.Linear(128, 10)
)
optimizer = torch.optim.Adam(model.parameters(), lr=0.005)
loss = nn.CrossEntropyLoss()
model.train()
train_x = torch.from_numpy(x_train)
train_y = torch.from_numpy(y_train)
for epoch in range(25):
    for idx in torch.randperm(len(train_x)).split(64):
        optimizer.zero_grad()
        loss(model(train_x[idx]), train_y[idx]).backward()
        optimizer.step()
model.eval()

@torch.no_grad()
def predict(inputs):
    return model(inputs).argmax(1)

def report(adv, clean=x, labels=y):
    original_ok = predict(clean).eq(labels)
    attacked_ok = predict(adv).eq(labels)
    n_clean = int(original_ok.sum())
    flips = int((original_ok & ~attacked_ok).sum())
    delta = (adv - clean).abs().flatten(1).amax(1)
    print({
        "n": len(labels), "clean_correct": n_clean,
        "clean_accuracy": float(original_ok.float().mean()),
        "empirical_robust_accuracy": float(
            (original_ok & attacked_ok).float().mean()
        ),
        "successful_flips": flips,
        "asr": flips / n_clean if n_clean else None,
        "max_linf": float(delta.max()),
    })

if __name__ == "__main__":
    report(x)
```

```bash
python lab.py
```

Check that the clean model is sufficiently accurate before testing. If not, revisit training and the evaluation split. Each separate run trains the toy model with the same seed; for a customer engagement use a frozen, approved model snapshot instead.

## Tool 1 - ART: the general-purpose adversarial ML assessment toolbox

![A researcher assesses a bank risk-scoring decision engine with two application forms and differing model outcomes.]({{ '/assets/images/aml-attack-surface/art.jpg' | relative_url }}){: .illustration}

*Figure 1. A risk-scoring model is part of the attack surface. A change in a decision or the exposure of prediction information may matter even when the API itself is correctly secured.*

### What ART does

**Adversarial Robustness Toolbox** ([GitHub](https://github.com/Trusted-AI/adversarial-robustness-toolbox)) supports a broad range of evasion, poisoning, extraction and inference methods. Its estimator abstraction lets the tester wrap compatible ML frameworks and, for certain attacks, a black-box prediction function.

Use ART when the customer asks for more than robustness testing: model confidentiality, training-data privacy and pipeline integrity, along with evasion. ART is not a single-click scanner: each attack has model and data requirements.

**In an assessment:** it covers several distinct AML assessment families under one estimator-oriented interface.

### The engagement: A bank's AI risk-scoring model

A bank introduces a risk-scoring classifier into a review workflow. An application calls the model, receives a risk class, and routes the case to routine or enhanced review. The customer asks the security team to evaluate model integrity and confidentiality, not to audit lending policy or manipulate real customer decisions.

The conventional application test covers authentication and access control. The AML assessment asks whether the classifier is sensitive to valid, restricted input changes and whether its outputs disclose information about training records.

**Customer requirement:** assess decision integrity, prediction-output confidentiality and, if separately authorised, training-pipeline integrity.

**Threat model:** compare an external user who controls only approved application fields with a white-box tester working on an offline model snapshot. These are different access assumptions and must not be conflated.

#### Pentest workflow

```text
Approved model + input contract
    -> clean baseline
    -> constrained perturbation / privacy experiment
    -> verify validity + compare control
    -> evidence of model-level weakness (if observed)
    -> authorised downstream impact validation
```

| Test objective | What to request | What would justify further investigation? |
|---|---|---|
| Decision integrity | Feature types, allowed ranges, immutable fields, threshold | A valid change alters the class reliably |
| Prediction privacy | Approved output interface and controlled member/non-member records | Held-out inference advantage over an appropriate baseline |
| Model confidentiality | Approved prediction interface and query cap | Surrogate fidelity above a meaningful baseline |
| Training integrity | Disposable pipeline and provenance records | Controlled contaminated data changes behaviour without being detected |

**Lab bridge:** start with the public digit classifier to learn bounded evasion and membership inference without using bank records. In the customer assessment, replace the toy estimator and pixel constraints with the customer's model, feature contract, valid tabular records and business decision threshold. A digit misclassification is not itself evidence of a banking risk.

### Test ART-01: Can bounded input perturbations change the classifier's decision?

**Access:** white-box. **Method:** projected gradient descent (PGD). PGD iteratively adjusts an input within a fixed perturbation budget to increase the classification loss.

Save as `art_evasion.py`.

```python
import numpy as np
import torch
from art.estimators.classification import PyTorchClassifier
from art.attacks.evasion import ProjectedGradientDescent
from lab import model, loss, optimizer, x, y, report

classifier = PyTorchClassifier(
    model=model, loss=loss, optimizer=optimizer,
    input_shape=(1, 8, 8), nb_classes=10,
    clip_values=(0.0, 1.0), device_type="cpu"
)
attack = ProjectedGradientDescent(
    estimator=classifier, norm=np.inf,
    eps=0.10, eps_step=0.02, max_iter=20,
    num_random_init=3, targeted=False, verbose=False
)
adv = attack.generate(x=x.numpy(), y=y.numpy())
assert np.max(np.abs(adv - x.numpy())) <= 0.10001
report(torch.from_numpy(adv.astype(np.float32)))
np.savez_compressed("evidence/art_pgd.npz",
                    clean=x.numpy(), adversarial=adv, labels=y.numpy())
```

```bash
python art_evasion.py | tee evidence/art_evasion.log
```

**What to look for:** elevated ASR, decreased empirical robust accuracy and valid input bounds. Epsilon 0.10 on this dataset is a demonstration budget; it is not a universal security threshold. Check that modified inputs still correspond to their original digit through representative visual review.

**Potential finding:** Insufficient classifier robustness to bounded input variation.

In a customer assessment, confirm the observed class change crosses a meaningful decision threshold under valid input constraints. For tabular applications, immutable and categorical fields and interdependent values cannot simply be treated as unrestricted continuous variables.

### Test ART-02: Is membership information detectable from model predictions?

**Access:** controlled local model with known members/non-members. A score-based membership attack consumes the prediction patterns. For a customer engagement establish which outputs and auxiliary knowledge an attacker could realistically obtain.

The target model's training split must not be confused with the attack model's training split. Use one subset of members/non-members to calibrate the membership classifier and disjoint records for evaluating it.

Save as `art_privacy.py`.

```python
import numpy as np
from sklearn.metrics import balanced_accuracy_score
from art.estimators.classification import PyTorchClassifier
from art.attacks.inference.membership_inference import MembershipInferenceBlackBox
from lab import model, loss, optimizer, x_train, y_train, x_test, y_test

clf = PyTorchClassifier(
    model=model, loss=loss, optimizer=optimizer,
    input_shape=(1, 8, 8), nb_classes=10,
    clip_values=(0.0, 1.0), device_type="cpu"
)
# Random, disjoint attack calibration / evaluation subsets.
rng = np.random.default_rng(42)
m = rng.permutation(len(x_train))
n = rng.permutation(len(x_test))
m_cal, m_eval = m[:200], m[200:400]
n_cal, n_eval = n[:200], n[200:400]

attack = MembershipInferenceBlackBox(clf, attack_model_type="rf")
attack.fit(x=x_train[m_cal], y=y_train[m_cal],
           test_x=x_test[n_cal], test_y=y_test[n_cal])
member = attack.infer(x_train[m_eval], y_train[m_eval])
nonmember = attack.infer(x_test[n_eval], y_test[n_eval])
pred = np.concatenate([np.asarray(member).ravel(),
                       np.asarray(nonmember).ravel()])
truth = np.r_[np.ones(len(m_eval)), np.zeros(len(n_eval))]
print("membership_balanced_accuracy:",
      balanced_accuracy_score(truth, pred))
print("chance_baseline:", 0.5)
```

```bash
python art_privacy.py | tee evidence/art_privacy.log
```

**What to look for:** statistically meaningful advantage over chance, member/non-member recall, and repeatability across independent splits. Also compare a simple correctness-based baseline. This toy model may not show significant leakage; a near-chance result is legitimate evidence for this particular experiment.

**Potential finding:** Training-record membership is inferable from prediction outputs. Membership is not equivalent to retrieving the underlying record. Establish the sensitivity of membership itself and the access assumptions before assigning severity.

### Additional ART modules to scope

The lab does not cover these modules. Check the official documentation for the configurations each one supports.

| Test | Module family | Test design and evidence |
|---|---|---|
| Black-box evasion | HopSkipJump, SquareAttack | Approved bounded prediction interface; compare clean and changed samples and count actual queries, not just iterations |
| Attribute inference | AttributeInferenceBlackBox | Use consented/synthetic records with withheld attributes; compare against an auxiliary-data-only baseline |
| Model extraction | CopycatCNN, KnockoffNets | In a disposable local model experiment, compare a surrogate's fidelity on independent test data under a pre-agreed query cap |
| Training integrity | PoisoningAttackBackdoor | Compare clean and contaminated retraining runs in isolation; measure trigger success, clean accuracy and pipeline detection controls |
| Defence validation | Repeat the original applicable attack | Compare before/after at equivalent budgets and check utility loss; include adaptive evaluation |

### Evidence-to-finding decision: ART

| Result | Pentester's conclusion |
|---|---|
| Perturbations exceed permitted bounds or produce impossible records | Invalid experiment; do not report a bypass |
| Class changes for valid inputs in the offline model | Model-level sensitivity, subject to deployment constraints |
| End-to-end validation observes a consequential wrong decision | Report the verified application consequence and required access |
| Privacy result exceeds a justified baseline on disjoint records | Investigate membership information exposure; do not claim record reconstruction |

**Remediation:** consider constraint-aware adversarial training, better data validation and independent controls for integrity; output minimisation, generalisation/privacy controls and monitoring for confidentiality; data provenance and retraining approval for pipeline risk. Reassess with the same threat model.

**Retest:** use a frozen evaluation set, equivalent access and constraints, and separately test the revised model with withheld evidence. Reassess utility and decision quality on clean data.

**Documentation:** [ART estimator APIs](https://adversarial-robustness-toolbox.readthedocs.io/en/latest/modules/estimators/classification.html), [evasion APIs](https://adversarial-robustness-toolbox.readthedocs.io/en/latest/modules/attacks/evasion.html), [membership inference](https://adversarial-robustness-toolbox.readthedocs.io/en/main/modules/attacks/inference/membership_inference.html), [project documentation](https://adversarial-robustness-toolbox.readthedocs.io/).

## Tool 2 - Foolbox: measure the robustness curve

![Two nearly identical documents enter a vision classifier and receive different classifications.]({{ '/assets/images/aml-attack-surface/foolbox.jpg' | relative_url }}){: .illustration}

*Figure 2. Vision robustness is about whether appropriately bounded changes to content affect the same underlying decision.*

### What Foolbox does

While ART provides broader coverage, Foolbox ([GitHub](https://github.com/bethgelab/foolbox)) is especially convenient for comparing adversarial robustness under several perturbation budgets. It supports differentiable PyTorch, TensorFlow and JAX models and multiple attack families. In practice, use gradient-based methods for white-box and compatible decision-based methods for black-box experiments.

**In an assessment:** the same attack can evaluate multiple epsilon values, producing a comparable robustness curve rather than a single failure.

### The engagement: An automated document-classification service

A customer processes uploaded business documents using an image classifier that decides how to route each document. The application works well on clean test images, but the customer wants to know how the model behaves under valid input variation.

**Customer requirement:** measure empirical robustness across realistic perturbation budgets and determine whether the model meets the agreed tolerance.

**Threat model:** the user can submit documents in the supported format; a white-box laboratory model is provided for stress testing. A real submitted document must retain its underlying document type and satisfy the upload contract.

#### Pentest workflow

```text
Labelled originals -> frozen classifier -> clean results
        |                                  |
        +-> bounded variations -> classifier
                                           |
                         compare per budget + check validity
```

Request raw images, the preprocessing and scaling contract, class labels, acceptance thresholds and an offline model. Agree on the pixel domain and allowed perturbation budgets separately from natural changes such as cropping and blur.

**Lab bridge:** the handwritten digit dataset substitutes for the customer documents; the measured result describes class robustness. Use the actual customer document types and deployed output threshold when translating results into a document-routing finding.

### Test FB-01: At what perturbation budget does model robustness degrade?

Save as `foolbox_curve.py`.

```python
import csv
import foolbox as fb
import torch
from lab import model, x, y, predict

fmodel = fb.PyTorchModel(model, bounds=(0, 1), device="cpu")
attack = fb.attacks.LinfPGD(steps=20)
epsilons = [0.02, 0.05, 0.10, 0.15]
clean_ok = predict(x).eq(y)
raw, clipped, success = attack(fmodel, x, y, epsilons=epsilons)

with open("evidence/foolbox_curve.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["epsilon", "clean_accuracy", "robust_accuracy", "asr"])
    writer.writerow([0, float(clean_ok.float().mean()),
                     float(clean_ok.float().mean()), 0])
    for eps, adv, hits in zip(epsilons, clipped, success):
        robust = clean_ok & ~hits
        flip = clean_ok & hits
        row = [eps, float(clean_ok.float().mean()),
               float(robust.float().mean()),
               float(flip.sum() / clean_ok.sum()) if clean_ok.any() else None]
        assert float((adv - x).abs().max()) <= eps + 1e-5
        writer.writerow(row)
        print(row)
```

```bash
python foolbox_curve.py
```

**Illustrative output, not lab measurements:**

| L-infinity epsilon | Clean accuracy | Empirical robust accuracy | ASR |
|---:|---:|---:|---:|
| 0 | 96% | 96% | 0% |
| 0.02 | 96% | 90% | 6.25% |
| 0.05 | 96% | 75% | 21.88% |
| 0.10 | 96% | 40% | 58.33% |

Plot epsilon on the horizontal axis and robust accuracy on the vertical axis. Report a reasonable operating-point budget, not just the most extreme one. Repeat randomised runs; take the union of valid successes at each budget for a stronger empirical assessment.

**Potential finding:** Model fails the agreed robustness requirement at realistic perturbation budgets. For a real vision system, assess the actual preprocessing, perceptual plausibility, deployed decision and any secondary validation.

### Evidence-to-finding decision: Foolbox

| Evidence | Example interpretation |
|---|---|
| Robust accuracy stays above customer target throughout agreed budget | No weakness observed within this experiment; not proof of immunity |
| Robust accuracy drops below the agreed limit | Confirm legitimate inputs, repeat tests and investigate task-specific errors |
| Drop occurs only for illegible documents | Do not treat it as adversarial evidence for readable documents |

**Remediation:** targeted robustness training and testing, data-quality improvements, deployment-consistent preprocessing and independent validation of critical decisions.

**Retest:** reproduce the original robustness curve on the revised model and check held-out test samples at each agreed epsilon. Retain attack parameters and any independent baseline.

**Documentation:** [Foolbox getting started](https://foolbox.jonasrauber.de/guide/getting-started), [project repository](https://github.com/bethgelab/foolbox).

## Tool 3 - CleverHans: establish standard attack baselines

![A researcher tests a protective glass enclosure around a neural network using independent test instruments.]({{ '/assets/images/aml-attack-surface/cleverhans.jpg' | relative_url }}){: .illustration}

*Figure 3. Testing the claimed protection, rather than assuming that a robust-looking result proves the model safe.*

### What CleverHans does

CleverHans ([GitHub](https://github.com/cleverhans-lab/cleverhans)) is useful for reproducing classic adversarial-example baselines with compact attack functions. It is particularly helpful for comparing single-step and iterative attack results. It is not a substitute for broader attack coverage; check compatibility before relying on it.

**In an assessment:** its compact implementations make established baselines easy to inspect, reproduce and compare. A real assessment still needs attacks chosen for the actual threat model.

### The engagement: Validate an AI vendor's robustness claim

A vendor supplies a vision model and presents a report showing resistance to a simple single-step adversarial attack. The customer's security architect wants independent validation before relying on that claim in a workflow where the decision matters.

**Customer requirement:** check how the claimed protection behaves under comparable single-step and iterative stress tests.

**Threat model:** offline model weights and preprocessing are available. No claim is made about a label-only external attacker based on these white-box tests alone.

#### Pentest workflow

```text
Same model, same clean inputs, same epsilon
              |                 |
           single-step       iterative
              |                 |
          measure ASR       measure ASR
              +-------- compare --------+
```

Ask the vendor for the exact attack, norm, epsilon, steps, restart count, labelled test set, preprocessing, defence configuration and attack evaluation methodology. Use the same input units and comparable constraints for a fair comparison.

**Lab bridge:** the shared digit classifier provides a neutral example that illustrates the comparison. The toy model has no vendor defence; do not present its results as evidence that an actual defence fails.

### Test CH-01: Does an iterative attack reveal weakness missed by a simpler test?

Compare FGSM (a single gradient-based step) and PGD (multiple constrained steps) using the same valid input domain and epsilon. Save as `cleverhans_baseline.py`.

```python
import numpy as np
from cleverhans.torch.attacks.fast_gradient_method import fast_gradient_method
from cleverhans.torch.attacks.projected_gradient_descent import projected_gradient_descent
from lab import model, x, y, report

eps = 0.10
fgsm = fast_gradient_method(
    model, x, eps, np.inf, clip_min=0., clip_max=1., y=y
)
pgd = projected_gradient_descent(
    model, x, eps, 0.02, 20, np.inf,
    clip_min=0., clip_max=1., y=y
)
for name, adv in [("FGSM", fgsm), ("PGD", pgd)]:
    assert float((adv-x).abs().max()) <= eps + 1e-5
    print(name)
    report(adv.detach())
```

```bash
python cleverhans_baseline.py | tee evidence/cleverhans.log
```

**What to look for:** whether the model withstands both baseline tests at equal budgets. Lower PGD robustness is common and by itself does not establish gradient masking. If gradients appear uninformative or results are inconsistent, investigate with appropriate independent methods, e.g. supported SPSA, while matching budgets and counting queries.

**Potential finding:** Claimed model robustness is not supported by iterative evaluation. Suspected gradient masking is an investigation hypothesis, not a conclusion from one metric comparison.

### Evidence-to-finding decision: CleverHans

A vendor's claim is narrower than a guarantee. If a stronger iterative evaluation reveals valid misclassifications, document the exact claim, relevant conditions and observed gap. If both methods fail to find misclassifications, report the tested budgets and limitations. An apparent difference between FGSM and PGD is not sufficient evidence of gradient masking.

**Remediation:** validate against a broader, adaptive attack suite rather than optimising a defence against the simplest baseline only.

**Retest:** repeat the claimed comparison with the same benchmark and parameters, then independently test other compatible configurations to avoid validating only the defence's training objective.

**Documentation:** [CleverHans repository](https://github.com/cleverhans-lab/cleverhans), [PyTorch PGD implementation and parameters](https://github.com/cleverhans-lab/cleverhans/blob/master/cleverhans/torch/attacks/projected_gradient_descent.py).

## Tool 4 - TextAttack: evaluate semantic robustness of NLP classifiers

![Two similar pieces of text with small edits pass through a language classification engine and receive different outputs.]({{ '/assets/images/aml-attack-surface/textattack.jpg' | relative_url }}){: .illustration}

*Figure 4. A text classifier can react differently to input variation even when a human judges that the intended meaning remains the same.*

### What TextAttack does

TextAttack ([GitHub](https://github.com/QData/TextAttack)) packages NLP experiments into recipes with a goal, transformations, constraints and search strategy. It is most useful when the assessment concerns classification decisions rather than an LLM's open-ended conversational output.

**In an assessment:** its recipe abstraction combines an attack objective, text transformations, constraints and a search strategy.

### The engagement: An NLP-powered message-routing system

A customer uses an NLP classifier to route incoming service messages to the correct specialist team. Examples include billing questions, technical incidents and account requests. Accuracy on a clean evaluation set is high, but the customer wants confidence that minor linguistic variation does not create unreliable routing.

**Customer requirement:** determine whether semantically equivalent messages are handled consistently, including domain-specific language and expected typographical mistakes.

**Threat model:** a user can submit ordinary messages within the normal input schema. The tester has access to a public or offline classification model, or a score-returning classification interface where compatible.

#### Pentest workflow

```text
Labelled text -> original prediction
        |
    bounded text variation
        |
 check meaning / intent / language validity
        |
 compare prediction + retain valid samples
```

Request representative labelled text, supported languages and intent categories, model preprocessing, tokenizer details, output class mapping and an agreed query budget. Establish who will judge semantic validity. Separate a true change of intent from a model error.

**Lab bridge:** public movie-review sentiment is a safe, easily understood classification task. It illustrates how meaning-preserving variations can challenge classification. A customer test must use the customer's intent labels, vocabulary, language and routing rules.

### Test TA-01: Does the classifier change its prediction after an acceptable text edit?

Use public movie-review sentiment classification for this lab. No customer data or live service is necessary. Model and dataset downloads require network access; record their revisions if publishing results. Use a separate virtual environment.

```bash
python -m venv .venv-text
source .venv-text/bin/activate
python -m pip install textattack
textattack list attack-recipes
textattack attack --help
mkdir -p evidence
textattack attack --model bert-base-uncased-mr \
  --recipe textfooler --num-examples 30 \
  --log-to-csv evidence/textfooler.csv
textattack attack --model bert-base-uncased-mr \
  --recipe deepwordbug --num-examples 30 \
  --log-to-csv evidence/deepwordbug.csv
```

TextFooler explores word substitutions; DeepWordBug tests character-level alterations. Use the same evaluation records and comparable constraints when comparing methods. Check supported CLI flags in your installed version, particularly query-budget and logging options.

**Example evidence format (illustrative):**

| Original text | Modified text | Original prediction | Changed prediction | Semantic review |
|---|---|---|---|---|
| A thoughtful, beautifully acted drama. | A thoughtful, beautifuly acted drama. | Positive | Negative | One-character typo, meaning preserved; candidate finding |

A modified text that changes sentiment, negation, intent or relevant policy meaning is not valid evidence of an evasion vulnerability. Semantic similarity scores alone cannot guarantee equivalence.

**What to look for:** successful, failed and skipped attacks; clean/attacked accuracy; success rate among initially correctly classified records; queries and modification rate; human-reviewed validity of the changes.

**Potential finding:** NLP classification is unstable under semantically equivalent variation.

In a customer system the same methodology can support authorised robustness testing of intent classification, document classification and other text-based decision components. Replace the public model with a compatible wrapper, reproduce preprocessing and class mapping, and validate that a changed model decision affects application behaviour. A model-level miss does not by itself demonstrate a compromised application or LLM jailbreak.

### Evidence-to-finding decision: TextAttack

| Observation | Treatment |
|---|---|
| Same task meaning, different class | Candidate robustness finding |
| Edited text changes the actual request or sentiment | Exclude as invalid |
| Model label unchanged, but downstream routing changes | Investigate application integration separately |
| Model label changes, but independent routing control preserves outcome | Record model-level weakness with compensating control |

**Remediation:** representative domain and language coverage, normalisation when meaning-preserving, adversarial augmentation, uncertainty handling and independent review for high-impact decisions.

**Retest:** reproduce human-reviewed pairs, add independent held-out variants, check original intent accuracy and confirm deployed routing behaviour. Use native-speaker review for each language being assessed.

**Documentation:** [TextAttack CLI examples](https://textattack.readthedocs.io/en/latest/3recipes/attack_recipes_cmd.html), [recipe API](https://textattack.readthedocs.io/en/master/3recipes/attack_recipes.html).

## Tool 5 - AugLy: assess ordinary real-world transformations

![The same benign photograph appears in original, resized, compressed and blurred forms as it passes through a content-processing machine.]({{ '/assets/images/aml-attack-surface/augly.jpg' | relative_url }}){: .illustration}

*Figure 5. A deployed model usually sees processed content rather than pristine inputs. Normal content transformations form an important robustness test surface.*

### What AugLy does

Not every adversary needs to calculate gradients. Many ML systems must process content after routine alterations such as resizing, re-encoding, blur, changes in typography or audio transformations. AugLy ([GitHub](https://github.com/facebookresearch/AugLy)) offers repeatable augmentations across image, text, audio and video.

Unlike Foolbox, an AugLy augmentation does not necessarily optimise against a model. A failure is often best described as an empirically demonstrated transformation-robustness weakness.

**In an assessment:** it offers repeatable, natural transformations across several input modalities and can be used without model gradients.

### The engagement: A multimedia upload and detection pipeline

A customer accepts images and other media from different devices. Before inference, the application resizes or re-encodes the content. The security team must evaluate whether the model remains dependable within the expected range of image processing conditions.

**Customer requirement:** evaluate classification stability under realistic and permitted transformations.

**Threat model:** an uploader can supply compliant media. The test does not depend on access to gradients or model source; ordinary transformations are applied to controlled, labelled media. Do not assume every degradation is a security exploit.

#### Pentest workflow

```text
Original content
    |-> unchanged upload / processing control
    |-> transformation A (e.g. resize)
    |-> transformation B (e.g. blur)
    +-> transformation C (e.g. compression)
                 |
       compare class-specific performance
```

Ask for file constraints, model input dimensions, the actual upload preprocessing chain and agreed transformations. Confirm a qualified reviewer can still identify the underlying content after transformation.

**Lab bridge:** use digit images and controlled blur to isolate a transformation's effect. The same test design can then be applied to the customer's media with the actual customer preprocessing chain, class metrics and format constraints.

### Test AUG-01: Does a model remain stable after everyday image transformations?

For this lab, turn public digit pixels into Pillow images, apply blur with different severities and resample to the model's original 8 x 8 input. Report the unchanged round-trip as a control so image conversion is not mistaken for a robustness weakness. Save as `augly_transforms.py`.

```python
import numpy as np
import torch
from PIL import Image
import augly.image as imaugs
from lab import x, y, report

def variant(radius):
    batch = []
    for sample in x:
        pixels = np.round(sample[0].numpy() * 255).astype(np.uint8)
        img = Image.fromarray(pixels).convert("RGB").resize((64, 64))
        if radius:
            img = imaugs.blur(img, radius=radius)
        img = img.convert("L").resize((8, 8))
        batch.append(np.asarray(img, dtype=np.float32) / 255.0)
    return torch.from_numpy(np.stack(batch)[:, None, :, :])

control = variant(0)
print("Unchanged image-processing round trip")
report(control)
for radius in [1, 2, 4]:
    print("blur radius =", radius)
    report(variant(radius), clean=control, labels=y)
```

```bash
python augly_transforms.py | tee evidence/augly.log
```

**What to look for:** accuracy and class-specific error changes relative to the round-trip control. Here the maximum pixel difference is descriptive, not a claimed L-infinity attack budget. Exclude cases where the digit itself becomes unreadable. In a real engagement, run transformations within agreed operational tolerances: image quality after upload, expected audio conditions or approved text normalisation cases.

**Potential finding:** Model is overly sensitive to routine transformations of otherwise valid inputs.

### Evidence-to-finding decision: AugLy

A visual transformation should represent real operating conditions. A catastrophic accuracy loss after an image becomes unreadable is not equivalent to a weakness under acceptable inputs. Compare each variant against the unchanged upload round trip and capture class-wise effects.

**Remediation:** realistic augmentation during training, validated preprocessing, quality checks and safe handling of ambiguous inputs. Confirm controls don't themselves destroy useful input information.

**Retest:** apply the same matrix of permitted transformations to the revised model and processing pipeline, including withheld examples; verify that a quality gate or normalisation step does not harm ordinary content.

**Documentation:** [AugLy image augmentation examples](https://github.com/facebookresearch/AugLy/blob/main/augly/image/README.md), [AugLy project](https://github.com/facebookresearch/AugLy).

## Tool 6 - Captum: investigate why the model made that decision

![A visual attribution analysis highlights a small irrelevant corner marker instead of the dog in an image, with paired images for validation.]({{ '/assets/images/aml-attack-surface/captum.jpg' | relative_url }}){: .illustration}

*Figure 6. A suspicious attribution can direct investigation toward a shortcut. A controlled intervention, rather than the heatmap alone, is needed to validate the hypothesis.*

### What Captum does

Captum ([GitHub](https://github.com/meta-pytorch/captum)) is primarily an interpretability library for PyTorch (with some robustness capabilities). It does not automatically prove a vulnerability; it helps develop and validate a hypothesis about the model's reliance on input features.

For a pentester, finding a weak shortcut can be more informative than generating a hundred examples of wrong predictions. But attribution is not causal proof. Validate hypotheses with controlled interventions and repeated samples.

**In an assessment:** it provides attribution methods that help the tester form interpretable hypotheses and prioritise controlled interventions.

### The engagement: A high-accuracy model may have learned a shortcut

A customer reports strong test accuracy for an image classifier but suspects its dataset has a correlation between class and a benign formatting marker introduced during data collection. The model may have learned the marker rather than visual features of the intended object.

**Customer requirement:** investigate whether the model's decisions depend on irrelevant features that can change without changing the true class.

**Threat model:** A PyTorch model and a test dataset are available. The auditor compares pairs of valid inputs that differ in one irrelevant detail. Production assets are not changed.

#### Pentest workflow

```text
Original image -> prediction + attribution
                   |
       form shortcut hypothesis
                   |
     valid paired intervention + matched control
                   |
     compare decisions across many samples
```

Ask for training-data collection details, allowed metadata and visual markers, model outputs, evaluation split, and a domain expert to define legitimate features. Choose an attribution baseline and justify it.

**Lab bridge:** on the public digit model, compare the effect of modifying highly and weakly attributed regions. The toy exercise illustrates the investigative technique; in a customer test, show marker dependence with valid paired inputs and repeated observations.

### Test CAP-01: Which regions contribute to the decision, and does removing a region matter?

Use Integrated Gradients (IG) to assign pixel attributions to the predicted digit class. A black baseline corresponds to no ink for this toy dataset. Test other sensible baselines when interpreting real inputs.

Save as `captum_attribution.py`.

```python
import numpy as np
import torch
from captum.attr import IntegratedGradients
from lab import model, x, y, predict

idx = int(torch.where(predict(x).eq(y))[0][0])
sample = x[idx:idx+1]
target = int(predict(sample)[0])
ig = IntegratedGradients(model)
attr, delta = ig.attribute(
    sample, baselines=torch.zeros_like(sample), target=target,
    n_steps=64, return_convergence_delta=True
)
heatmap = attr.detach().numpy()[0, 0]
np.savez_compressed("evidence/captum_ig.npz",
                    image=sample.numpy(), attribution=heatmap,
                    target=target, delta=delta.detach().numpy())

# Paired counterfactual check: remove the most attributed pixel
# and a least attributed pixel, separately, in the public toy image.
flat = np.abs(heatmap).ravel()
hi, lo = int(flat.argmax()), int(flat.argmin())
a, b = sample.clone(), sample.clone()
a.view(-1)[hi] = 0
b.view(-1)[lo] = 0
with torch.no_grad():
    print("target class:", target)
    print("approximation delta:", delta.detach().tolist())
    print("original / high / low logit:",
          [float(model(t)[0, target]) for t in [sample, a, b]])
```

```bash
python captum_attribution.py | tee evidence/captum.log
```

**What to look for:** attribution stability across equivalent examples and whether controlled changes result in the predicted behavioural difference. The convergence delta assesses numerical integration quality, not whether an explanation is faithful or causally correct. The single-pixel intervention is just a demonstration; in a customer experiment use meaningful regions, matched controls and multiple records.

**Potential finding:** Model relies on a non-semantic or attacker-controllable shortcut (only if independently demonstrated). A heatmap alone is supporting evidence, not a finding. For example, if the test dataset contains a benign formatting marker, test paired inputs with and without the marker while preserving the actual task label.

### Evidence-to-finding decision: Captum

| Evidence | Conclusion |
|---|---|
| Heatmap highlights an irrelevant region | A hypothesis for investigation |
| Matched, valid changes to the region repeatedly affect the model decision | Behavioural evidence of a shortcut |
| Result holds only on one sample or a single attribution baseline | Insufficient general evidence |
| A consequential deployment decision changes in a verified test | Report that business consequence under the confirmed access model |

**Remediation:** remove inappropriate correlations, improve training data, validate sensitive features, and repeat the controlled intervention on a revised model.

**Retest:** repeat the paired interventions using the new model, additional meaningful baselines and independently collected examples. Check that real task accuracy remains acceptable.

**Documentation:** [Integrated Gradients API](https://captum.ai/api/integrated_gradients.html), [Captum tutorial](https://captum.ai/docs/extension/integrated_gradients).

## From experiments to a customer report

Think of each test as a controlled experiment that may support a finding. Evidence is not simply a screenshot of a tool returning success; it must show why the result matters to the customer.

### Metrics to report

| Metric | Meaning |
|---|---|
| Clean accuracy | Correct predictions on unmodified samples / all samples |
| Empirical robust accuracy | Samples that are correctly classified initially and remain correct under the tested attack / all samples |
| Untargeted attack success rate (ASR) | Initially correct samples that become incorrect / initially correct samples |
| Targeted ASR | Eligible initially non-target samples reaching the specified target / eligible samples |
| Perturbation budget | Permitted change in input units, e.g. L-infinity epsilon on pixels scaled to [0, 1] |
| Query cost | Prediction requests or examples evaluated, clearly distinguishing the two |
| Membership balanced accuracy | Mean of member recall and non-member recall; chance baseline 50% |
| Surrogate fidelity | Agreement between target and independently evaluated surrogate predictions |
| Trigger success rate | Fraction of eligible trigger-bearing samples reaching the specified class in a controlled training experiment |

For a security classifier, additionally measure class-specific false negatives and false positives. For OCR, report character/word error rate or field-extraction accuracy; classification accuracy is insufficient. For face verification, false acceptance/rejection at the actual threshold matters.

Robust accuracy from an attack is empirical, not a guarantee. Failure to find an adversarial example does not prove no adversarial example exists.

### Reusable test catalogue

| ID | Tool | Test | Essential evidence |
|---|---|---|---|
| AML-01 | ART | White-box bounded evasion | Clean/robust accuracy, ASR, valid perturbations |
| AML-02 | ART | API black-box robustness | Query count, access assumptions, valid input/output pairs |
| AML-03 | ART | Constraint-aware tabular robustness | Valid feature changes, immutable-field checks, decision impact |
| AML-04 | ART | Membership inference | Disjoint calibration/evaluation, balanced accuracy, baseline |
| AML-05 | ART | Attribute inference | Incremental accuracy over auxiliary baseline |
| AML-06 | ART | Surrogate fidelity | Independent evaluation, query cap, fidelity versus baseline |
| AML-07 | ART | Isolated training-data integrity | Clean vs contaminated runs, trigger success, pipeline controls |
| AML-08 | ART | Defence revalidation | Matched-budget before and after, clean utility |
| AML-09 | Foolbox | Empirical robustness curve | Multiple epsilons, robust accuracy, valid examples |
| AML-10 | Foolbox | Compatible decision-based robustness | Success, access and actual query costs |
| AML-11 | CleverHans | FGSM/PGD baseline | Comparable budgets, reproducibility |
| AML-12 | TextAttack | Word-level semantic robustness | Valid semantic equivalence, ASR, edits, queries |
| AML-13 | TextAttack | Character-level robustness | Valid text pairs, success/skips, modification rate |
| AML-14 | TextAttack | Text-classifier component robustness | Class-wise false negatives and end-to-end confirmation |
| AML-15 | AugLy | Image/video transformation tests | Per-transform performance versus control |
| AML-16 | AugLy | Text normalisation robustness | Legitimate transformed text pairs |
| AML-17 | AugLy | Audio transformation robustness | Detection/match rates within realistic tolerances |
| AML-18 | Captum | Shortcut feature investigation | Attribution plus counterfactual evidence |
| AML-19 | Captum | Explanation of confirmed model weakness | Before/after attribution using same target and baseline |
| AML-20 | Captum | Sensitive or proxy feature dependence | Matched valid interventions; actual decision effect |

### Example finding: insufficient adversarial robustness

A hypothetical example showing the format. The numbers are illustrative.

| Field | Value |
|---|---|
| Finding ID | AML-ROB-01 |
| Title | Image classifier exhibits insufficient adversarial robustness under the approved input budget |
| Affected asset | Document-type classification model, evaluation build |
| Access required | White-box offline model copy |
| Tools | ART, Foolbox |
| Precondition | Model receives valid, bounded image inputs |

**Observation:** On a held-out set of 500 test images, 480 were initially classified correctly. Under the agreed perturbation budget, 280 of those 480 changed to an incorrect class.

| Evidence | Illustrative value |
|---|---:|
| Clean accuracy | 96% |
| Empirical robust accuracy | 40% |
| Successful adversarial changes | 280 |
| Untargeted ASR | 58.33% |
| Maximum L-infinity perturbation | 0.10 on [0, 1] inputs |

**Business impact:** Incorrect document classification may lead to misrouting or incorrect downstream processing. The laboratory result demonstrates model sensitivity, not bypass of a deployed verification workflow. The latter requires a scope-approved end-to-end confirmation.

**Severity:** Conditional on exploitability in the deployed threat model, decision consequences, and compensating controls; do not rate from ASR alone.

**Recommendation:** Validate the model using approved input constraints, expand robustness testing and mitigation, and add independent checks where decisions have real impact.

**Retest:** Repeat with the same frozen evaluation set and budget, plus independent attacks not used for mitigation tuning; verify no unacceptable regression in clean accuracy.

### Evidence package checklist

- Model identifier/hash and version, framework versions and preprocessing.
- Test ID, date, seed, attack parameters, thresholds, access assumptions.
- Dataset identifiers, split hashes, sample count, class balance, exclusions.
- Clean and perturbed predictions, validity constraints and metrics with denominators and uncertainty.
- Representative original/modified sample pair(s), suitably redacted.
- Query counts and test logs; distinguish experiments from actual deployed exploits.
- Security impact and any independently verified downstream decision.
- Remediation and reproducible retest criteria.

## Common mistakes during an AI/ML penetration test

1. Treating these libraries as automated vulnerability scanners.
2. Attacking an input format different from the one the deployed model accepts.
3. Counting already misclassified samples as successful adversarial attacks.
4. Comparing attacks with different budgets and declaring a winner.
5. Generating impossible tabular records or text whose intended meaning changes.
6. Treating low attack success as proof that the model is secure.
7. Claiming model theft solely because two classifiers agree on a common dataset.
8. Confusing membership inference with recovery of training records.
9. Treating an attribution heatmap as proof of causality or a fairness violation.
10. Equating an offline model's error with real-world compromise.

## A practical engagement sequence

Use these six tools where the customer's system and attacker model justify them, rather than running every tool indiscriminately.

| Phase | Actions | Deliverable |
|---|---|---|
| Scope | Asset, input contract, model access, business decision and acceptance tests | Rules of engagement and test plan |
| Baseline | Freeze the model, evaluate clean data, identify class metrics and preprocessing | Clean evidence baseline |
| Test | Select applicable tools from the six tool sections and record settings and observations | Reproducible test artefacts |
| Validate | Check validity, repeat, compare controls and verify deployment consequences | Confirmed observations and rejected false positives |
| Report | Link observed weaknesses to impact, access and compensating controls | Customer findings and prioritised recommendations |
| Revalidate | Repeat original tests plus held-out examples and test clean performance | Remediation status and residual risk |

## Closing thoughts

Most conventional application vulnerabilities are associated with an implementation, configuration or trust boundary. Adversarial ML introduces another class of weakness: the learned decision function itself may fail when presented with valid but unexpected or adversarially selected inputs.

ART gives us breadth. Foolbox gives us perturbation-based robustness evaluation. CleverHans gives us reproducible baselines. TextAttack gives us structured text robustness experiments. AugLy captures realistic transformations. Captum helps investigate the model's decision.

None of the six is a complete security assessment in isolation, and neither an attack recipe nor an accuracy metric tells us the business impact by itself.

The pentester's role is to connect the experiment to an attacker model, opportunity, valid input, a reproducible outcome and a consequence. That is what converts adversarial machine learning from an academic benchmark into a security assessment.

### References and further reading

- [NIST AI 100-2 E2025: Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations](https://csrc.nist.gov/pubs/ai/100/2/e2025/final)
- [MITRE ATLAS](https://atlas.mitre.org/). Use current technique identifiers when mapping confirmed findings rather than assuming exact matches.
- [OWASP Machine Learning Security Top 10](https://owasp.org/www-project-machine-learning-security-top-10/)

**The six tools**

- [ART: Adversarial Robustness Toolbox](https://github.com/Trusted-AI/adversarial-robustness-toolbox)
- [Foolbox](https://github.com/bethgelab/foolbox)
- [CleverHans](https://github.com/cleverhans-lab/cleverhans)
- [TextAttack](https://github.com/QData/TextAttack)
- [AugLy](https://github.com/facebookresearch/AugLy)
- [Captum](https://github.com/meta-pytorch/captum)

