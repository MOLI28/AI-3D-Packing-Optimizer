# 📦 AI-Driven 3D Packing Optimizer**
[🚀 CLICK HERE TO VIEW THE LIVE APPLICATION 🚀](https://ai-3d-packing-optimizer-mrml9fvedyuayqyi8rcbva.streamlit.app/)**

![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Framework](https://img.shields.io/badge/Framework-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Data Science](https://img.shields.io/badge/Stack-Pandas%20%7C%20NumPy-150458?logo=pandas&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-success)

An intelligent, operations-focused Decision Support System (DSS) designed to solve the complex **Three-Dimensional Bin Packing Problem (3D-BPP)**. This application maximizes volumetric efficiency, enforces real-world physics constraints (Center of Gravity, Fragility), and minimizes "Dimensional Weight" shipping costs for enterprise logistics.

---

## 📑 Table of Contents
1. [System Interface & Dashboards](#system-interface--dashboards)
2. [Core Architecture & Algorithm](#core-architecture--algorithm)
3. [Key Features & Business Value](#key-features--business-value)
4. [Technology Stack](#technology-stack)
5. [Directory Structure](#directory-structure)
6. [Local Installation](#local-installation)
7. [API & Data Schemas](#api--data-schemas)
8. [Future Roadmap](#future-roadmap)

---
## System Interface & Dashboards

### 1. Data Ingestion & Parameterization
![Data Ingestion](ui_dashboard.png)
*Figure 1: The main interface allowing for custom container sizing and bulk JSON manifest uploads. The system instantly normalizes the schema and enforces data types via custom Pandas middleware.*

### 2. The 3D Digital Twin Render
![3D Digital Twin](3d_twin.png)
*Figure 2: The interactive Plotly engine rendering the optimized load. Safety constraints are successfully applied, ensuring fragile items (Red) are never crushed under heavy mass (Green).*

### 3. Analytics & Business Intelligence Scorecard
![Analytics Scorecard](analytics.png)
*Figure 3: The BI scorecard predicting capacity, analyzing Center of Gravity (CoG) for transport safety, and offering actionable downsizing recommendations to reduce freight costs.*

---

## Core Architecture & Algorithm

Because exact 3D-BPP is an **NP-Hard** computational challenge, a brute-force approach causes unacceptable latency. This engine achieves sub-2-second execution times by utilizing a proprietary **Layer-Building Shelf Heuristic (H1)**.

### Execution Pipeline:
1. **Multi-Key Sorting $O(n \log n)$:** The Pandas engine sanitizes the input matrix and sorts cargo in descending order, primarily by physical Height (Y-axis) and secondarily by Base Area (X $\times$ Z axes).
2. **Shelf Initialization:** The tallest unplaced item establishes the maximum physical "ceiling" for the current horizontal layer.
3. **2D Floor Packing (AABB Logic):** The engine searches for open (X, Z) coordinate intersections on the current shelf's floor, utilizing Axis-Aligned Bounding Box (AABB) collision detection to ensure zero mesh intersection.
4. **Vertical Ascension:** Once a layer reaches maximum density, the engine increments the Y-baseline and initializes a new shelf, terminating if the global container height is breached.

---

## Key Features & Business Value

* **Dynamic Parameterization:** Input exact physical boundaries (Width, Height, Depth) for any container, simulating anything from a wooden crate to a 53-foot commercial truck.
* **Physics-Based Safety Limits:** Automatically prevents heavy items from being stacked on top of fragile cargo, and continuously calculates the aggregate midpoint to prevent vehicle rollover risks.
* **Predictive Sizing Analytics:** Analyzes remaining "air gaps" to suggest exact dimensions for smaller, cheaper container alternatives.
* **Multi-Bin Overflow Logistics:** Automatically segments leftover cargo if the primary container is filled, predicting the exact minimum fleet size required.
* **Exportable Packing Manifests:** Generates a downloadable step-by-step physical loading guide with exact `(X, Y, Z)` placement coordinates for warehouse floor workers.

---

## Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend UI** | `Streamlit` | Interactive Decision Support System (DSS), State Management |
| **Data Pipeline** | `Pandas`, `NumPy` | JSON Ingestion, Matrix Operations, Schema Normalization |
| **Logic Engine** | `Python 3.10+` | 3D Spatial Heuristics, Physics (CoG) Engine |
| **Visual Render** | `Plotly Graph Objects` | High-fidelity 3D Mesh Generation, Hover Analytics |

---

##  Directory Structure

```text
AI-3D-Packing-Optimizer/
│
├── .streamlit/
│   └── config.toml             # UI theming and layout configurations
├── assets/
│   └── (dashboard images for README)
│
├── app.py                      # Main Streamlit execution script
├── core_algorithm.py           # 3D-BPP Heuristic and AABB math logic
├── test_manifest.json          # Sample dataset for testing
│
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git tracking exclusions
└── README.md                   # System documentation
```

## Local installation

To run this application on your local machine, ensure you have Python 3.10+ installed.

1. **Clone the repository:**
```bash
git clone [https://github.com/MOLI28/AI-3D-Packing-Optimizer.git](https://github.com/MOLI28/AI-3D-Packing-Optimizer.git)
cd AI-3D-Packing-Optimizer
```
2. **Create a Virtual Environment (Optional but Recommended):**
```bash
  python -m venv venv
  source venv/bin/activate  # On Windows use: venv\Scripts\activate
```

3. **Install dependencies:**
   ```bash
     pip install -r requirements.txt
   ```

4. **Launch the application:**
```bash
  streamlit run app.py
```
The application will automatically open in your default web browser at http://localhost:8501

## API & Data Schemas

The system requires bulk inventory uploads via JSON. Ensure your manifest follows this strict schema for accurate heuristic processing:

**Input Schema (`test_manifest.json`):**
```json
[
  {
    "item_id": "BOX-001",
    "name": "Heavy Engine Block",
    "width": 40,
    "height": 30,
    "depth": 40,
    "weight_kg": 120.5,
    "is_fragile": false
  },
  {
    "item_id": "BOX-002",
    "name": "Fragile Glassware Display",
    "width": 20,
    "height": 20,
    "depth": 20,
    "weight_kg": 8.2,
    "is_fragile": true
  }
]
```
## Future Roadmap
* [ ] **Weight Distribution Heatmap:** Add a 2D floor-plan view showing weight concentration.
* [ ] **Cylinder Support:** Upgrade the AABB logic to handle barrels and cylindrical cargo.
* [ ] **Database Integration:** Connect to PostgreSQL/AWS for live WMS (Warehouse Management System) sync.

---
## Developer

**Moli Maheshwari**  
B.Tech Computer Science Candidate (2028) | Banasthali Vidyapith  
**LinkedIn:** https://www.linkedin.com/in/moli-maheshwari-98a725313/  
**Email:** molimaheshwari28@gmail.com

