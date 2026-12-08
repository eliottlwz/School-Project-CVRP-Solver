# PROJECT CONTEXT — Vehicle Routing Optimization (VRP)

## Setting
CesiCDP is responding to a call for expressions of interest issued by ADEME (the French Agency for Ecological Transition) on new mobility solutions. The goal: win new markets and funding by proposing a logistics optimization solution with a positive environmental impact.

## Objective
Solve a **vehicle routing problem (VRP)** on a road network: visit a subset of cities and return to the starting point while **minimizing the total travel time**. Context: reduce travel and fuel consumption for deliveries.

---

## Mandatory constraints
Add **at least 2 constraints** among:
- **Time windows**: each city has an availability interval (e.g. 8 am–10 am)
- **Edge costs/restrictions**: some roads are more expensive or forbidden
- **Precedence between visits**: a city can only be visited after another one
- **Dynamic routes**: costs or availabilities that change during the solving process
- **Multiple vehicles**: several simultaneous sub-tours
- **Vehicle capacities**: each vehicle has a maximum load capacity (if multiple vehicles)
- **Load balancing**: fair distribution of cities among vehicles (if multiple vehicles)
- Custom constraint approved by the tutor

---

## Python code requirements (3 mandatory parts)
1. **Random instance generation** — parameters to be chosen and justified (complete or incomplete graphs, edge lengths, number of cities…)
2. **≥ 2 different solution methods** implemented
3. **Statistical study** of the experimental behavior of the algorithms

---

## Deliverables

### Deliverable 1 — Modeling (checkpoint, not graded)
Format: **Jupyter Notebook**
Validation: **meeting with the tutor** (not just a submission — an oral discussion to validate the model)
Content:
- Context + formal restatement of the problem
- Formal representation of the data, the problem, and the objective function
- Proof of the **theoretical complexity**
- Inclusion of **at least one additional constraint** at this stage (advice: integrate constraints early to save time on the final deliverable)
- Bibliographic references
- ⚠️ No solution methods at this stage

### Deliverable 2 — Final (graded)
Format: **Jupyter Notebook** (storytelling, readable and commented code, PEP 8)

**Part 1 — Modeling:**
- Updated formal model (from Deliverable 1)
- Description of the chosen solution algorithms

**Part 2 — Implementation & Evaluation:**
- Implementation of **at least 2 solution methods**
- Random instance generation (justified parameters: complete or incomplete graphs, edge lengths…)
- Demonstration on different test cases
- **Complete experimental study**:
  - Design of experiments
  - Analysis of performance and limitations
  - Justified improvement proposals

### Oral defense (graded)
- Results-oriented presentation
- Live code demonstration (small cases for smoothness)
- Reminder of context + objectives → achievements → results
- Transparency about challenges, completed/ongoing/upcoming steps
- **A schedule/timeline is appreciated**

---

## Grading scale
| Grade | Criterion |
|-------|-----------|
| A | Working program + theoretical complexity study + statistical study |
| B | Working program + statistical study (no theoretical study) |
| C | Working program without studies |
| D | Non-working program |

---

## Schedule
| Deadline | Milestone | Within the scope of the course block? |
|----------|-----------|---------------------------------------|
| End of June | Progress review — team presentation | ✅ Yes |
| End of July | Finalization + submission of the ADEME application | ❌ Out of scope |
| September 1 | Final ADEME deadline | ❌ Out of scope |

> The course block only covers: modeling → algorithm design → implementation → experimental study → end-of-June review.

---

## Technical constraints
- Language: **Python**
- Deliverable format: **Jupyter Notebook**
- Style: PEP 8, readable and commented code
- Each student is individually responsible for one complete solution
