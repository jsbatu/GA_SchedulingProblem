# Genetic Algorithm for Staff Scheduling Problem

This repository provides a web-based Decision Support System (DSS) that optimizes multi-department staff scheduling using a **Genetic Algorithm (GA)**. It models complex scheduling constraints to minimize penalty scores and generate optimal 30-day shift matrices.

🚀 **Live Demo:** [gaforbatuandokan.streamlit.app](https://gaforbatuandokan.streamlit.app/)

---

## 🛠️ System Architecture & Frameworks

- **Core Algorithm:** Pure Python implementation of a customized Genetic Algorithm (Crossover, Mutation, Tournament Selection, and Elitism).
- **Data Pipeline:** `pandas` for dynamic CSV parsing, filtering, and structural matrix indexing.
- **Frontend / GUI:** `Streamlit` for reactive UI data scaling, sidebar parameter sliders, and interactive rendering of scheduling matrices.

---

## 🧬 Algorithm & Mathematical Formulation

The optimization engine models the shift generation as a binary chromosome optimization task where each chromosome represents a matrix of $N \times 30$ ($N$: Number of Staff, $30$: Days).

### 1. Chromosome Representation
A candidate solution is represented as a 2D matrix where:
- `1` denotes an active shift (**NÖBET**).
- `0` denotes an off-day (**İZİN**).

### 2. Objective Function (Fitness Calculation)
The algorithm operates on a **minimization** objective. The goal is to drive the cumulative penalty score down to `0`. 

The cost evaluation function enforces the following penalty weights:

#### Hard Constraints (Sert Kısıtlar)
* **Monthly Workday Target (Weight: 100 per day variance):** Minimizes the absolute difference between the generated total shifts and the target workdays specified in the dataset for each staff member.
    $$\text{Penalty}_{H1} = \sum_{i=1}^{NUM\_STAFF} | \text{Actual Shifts}_i - \text{Target Shifts}_i | \times 100$$
* **Daily Minimum Capacity (Weight: 150 per missing staff):** Enforces that a minimum of 3 staff members must be active on any given day.
* **Daily Maximum Staff Cap (Weight: 30 per excess staff):** penalizes over-allocation if more than 5 staff members are scheduled on the same day.

#### Soft Constraints (Esnek Kısıtlar)
* **Experience & Seniority Balance (Weight: 20 per deficit unit):** Computes the daily average experience level. If the collective experience of the active shift falls below 5 years, a gradient penalty is applied to avoid placing junior staff on the same shift.

---

## 🚀 Evolutionary Operators & Pipeline

1.  **Initialization:** Generates a randomized initial population of size `POP_SIZE = 60`.
2.  **Evaluation:** Computes the fitness/penalty value for each candidate layout.
3.  **Selection:** Uses **Tournament Selection** (Size = 3) to pick high-performing parents while maintaining genetic diversity.
4.  **Crossover:** Executes a single-point crossover operator splitting staff sets to combine the historical structural strengths of both parent matrices.
5.  **Mutation (Rate: 0.05):** Applies random bit-inversion ($0 \leftrightarrow 1$) dynamically across the schedule array to escape local optima.
6.  **Elitism:** Preserves the top 2 absolute elite chromosomes unchanged into the next generation loop.
7.  **Termination:** Breaks the pipeline if a perfect schedule (`Penalty = 0`) is discovered or when execution completes `GENERATIONS = 150`.

---

## 📊 Dynamic Dataset Requirements

The application dynamically infers data structures from uploaded or local CSV matrices. The required data scheme must include:
- `Staff ID`: Unique text identifier.
- `Department`: Categorical classifier (e.g., ER, ICU, Pediatrics, General Medicine).
- `Workdays per Month`: Target numerical integer.
- `Years of Experience`: Numerical floating-point or integer.

---

## 💻 Local Installation & Setup

To execute the interactive dashboard locally, clone the workspace and install the tracked python binaries:

```bash
# Clone the repository
git clone [https://github.com/jsbatu/GA_SchedulingProblem.git](https://github.com/jsbatu/GA_SchedulingProblem.git)

# Navigate into the project root
cd GA_SchedulingProblem

# Install dependencies
pip install -r requirements.txt

# Run the Streamlit localized server
streamlit run main.py
