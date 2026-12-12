<div align="center">

# TAPAS

### Thermal Analysis & Planning for Adaptive Sustainability

**An Explainable AI and Geospatial Intelligence Platform for Urban Heat Mitigation**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Machine Learning](https://img.shields.io/badge/Machine_Learning-FF6F00?style=for-the-badge)
![GIS](https://img.shields.io/badge/Geospatial_Intelligence-2E7D32?style=for-the-badge)

**Detect Heat. Explain Drivers. Simulate Cooling. Optimise Interventions.**

[Overview](#-overview) •
[Features](#-key-features) •
[Results](#-results-and-achievements) •
[Installation](#-getting-started)

</div>

---

## 🌍 Overview

**TAPAS (Thermal Analysis & Planning for Adaptive Sustainability)** is an integrated geospatial intelligence and explainable machine learning platform designed to support data-driven urban heat mitigation planning.

TAPAS transforms real-world satellite observations into actionable planning insights by combining:

- Satellite-based land surface temperature analysis
- Statistical urban heat hotspot detection
- Explainable machine learning
- Physics-informed cooling intervention simulation
- Multi-objective portfolio optimisation
- Evidence-based urban planning reports

The platform bridges the gap between **urban heat detection and intervention planning** through a unified interactive dashboard.

---

## 📊 Results and Achievements

<div align="center">

| Metric | Achievement |
| :--- | :---: |
| Selectable Indian Cities | **20** |
| Cities with Bundled Satellite Observations | **19** |
| Quality-Masked Grid-Date Observations | **42,442** |
| Spatial Grid Resolution | **500 m** |
| Pune Spatial Holdout RMSE | **2.37°C** |
| New Delhi Spatial Holdout RMSE | **1.52°C** |
| Optical Model Inputs | **6** |
| Cooling Intervention Categories | **5** |

</div>

The reported RMSE values correspond to the city-specific unconstrained XGBoost models evaluated using spatial holdout validation.

---

## 🛰️ Satellite-Based Urban Heat Analysis

TAPAS integrates real satellite observations to analyse the spatial distribution and recurrence of urban surface heat.

| Data Source | Application |
| :--- | :--- |
| **Landsat** | Observed land surface temperature |
| **Sentinel-2** | Optical features for machine learning |
| **OpenStreetMap** | Urban infrastructure and intervention suitability evidence |

### Urban Heat Visualisation

<div align="center">

<img src="preview/TAPAS_Delhi_QA_Heatmap.png" width="90%" alt="TAPAS New Delhi Urban Heat Analysis">

*Satellite-derived urban land surface temperature visualisation — New Delhi, India.*

</div>

---

## 🚀 Key Features

### 01 — Hotspot Explorer

Identify urban areas experiencing significant and recurring surface heat.

- Interactive geospatial heatmaps
- Satellite acquisition date selection
- Statistically significant hotspot detection
- Connected hotspot clusters
- Recurring hotspot identification
- Grid-level temperature investigation

### 02 — AI Heat Drivers

Understand the factors influencing individual temperature predictions.

- XGBoost-based temperature modelling
- Observed versus predicted temperature comparison
- SHAP-based explainable artificial intelligence
- Feature contribution analysis
- Grid-level prediction interpretation

### 03 — Cooling Simulator

Compare potential urban cooling interventions under explicit physical and area assumptions.

| Intervention | Cooling Mechanism |
| :--- | :--- |
| Urban Trees | Shading and evapotranspiration |
| Cool Roofs | Increased solar reflectance |
| Green Roofs | Vegetation and evapotranspiration |
| Reflective Pavements | Reduced solar heat absorption |
| Water-Based Cooling | Evaporative cooling |

### 04 — Optimisation Lab

Generate and compare feasible cooling intervention portfolios using the **NSGA-II multi-objective optimisation algorithm**.

The optimisation framework considers:

- Estimated cooling potential
- Installation cost
- Maintenance requirements
- Water consumption
- Intervention feasibility

### 05 — Planning Reports

Transform geospatial and machine learning insights into structured, printable planning reports.

- Selected site information
- Satellite-derived temperature evidence
- Cooling intervention recommendations
- Portfolio comparisons
- Modelling assumptions
- Field verification requirements

### 06 — Data & Model Reliability

Support transparent interpretation of analytical results.

- City-level satellite data coverage
- Data quality assurance
- Model availability
- Spatial validation metrics
- Evidence and assumption transparency

---

## ⚙️ System Workflow

```mermaid
flowchart TD
    A[Satellite Data Acquisition] --> B[Quality Masking and Preprocessing]
    B --> C[Spatial Grid Generation]
    C --> D[Geospatial Feature Extraction]
    D --> E[Statistical Hotspot Detection]
    D --> F[XGBoost Temperature Modelling]
    F --> G[SHAP Explainability]
    E --> H[Hotspot Selection]
    G --> H
    H --> I[Cooling Intervention Simulation]
    I --> J[NSGA-II Portfolio Optimisation]
    J --> K[Interactive Planning Dashboard]
    K --> L[Planning Report Generation]
```

---

## 🧠 Core Methodologies

| Methodology | Purpose |
| :--- | :--- |
| Remote Sensing | Satellite-based urban surface analysis |
| Spatial Statistics | Identification of significant heat hotspots |
| XGBoost Regression | Land surface temperature modelling |
| SHAP | Explainable machine learning predictions |
| Physics-Informed Simulation | Conditional cooling estimation |
| NSGA-II | Multi-objective intervention optimisation |
| Spatial Holdout Validation | Evaluation of spatial model generalisation |

---

## 💻 Technology Stack

### Artificial Intelligence & Geospatial Processing

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![XGBoost](https://img.shields.io/badge/XGBoost-FF6600?style=flat-square)
![SHAP](https://img.shields.io/badge/SHAP-7B1FA2?style=flat-square)
![GeoPandas](https://img.shields.io/badge/GeoPandas-139C5A?style=flat-square)
![Rasterio](https://img.shields.io/badge/Rasterio-2E7D32?style=flat-square)

### Backend

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)

### Frontend & Visualisation

![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![MapLibre](https://img.shields.io/badge/MapLibre_GL-396CB2?style=flat-square)
![DeckGL](https://img.shields.io/badge/deck.gl-FF4081?style=flat-square)

---

## 🏙️ Interactive Demonstration

Explore the complete TAPAS workflow using Pune as a demonstration city.

| Step | Action |
| :---: | :--- |
| 1 | Select Pune from the city selector |
| 2 | Open Hotspot Explorer |
| 3 | Compare 30 April and 14 April 2026 observations |
| 4 | Select a hotspot grid |
| 5 | Investigate predictions using AI Heat Drivers |
| 6 | Simulate a Cool Roofs intervention |
| 7 | Compare portfolios in Optimisation Lab |
| 8 | Generate a printable Planning Report |

---

## 🛠️ Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/rudiously/TAPAS.git
cd TAPAS
```

### 2. Install Dependencies

```bash
bash scripts/setup.sh
```

### 3. Start the Backend

Activate your Python environment and execute:

```bash
bash scripts/start_backend.sh
```

### 4. Start the Frontend

Open a separate terminal and execute:

```bash
bash scripts/start_frontend.sh
```

### 5. Access the Application

| Service | URL |
| :--- | :--- |
| Interactive Dashboard | [localhost:5173](http://127.0.0.1:5173/) |
| Backend API | [localhost:8000](http://127.0.0.1:8000/) |
| API Documentation | [Swagger UI](http://127.0.0.1:8000/docs) |

---

## 🎯 Real-World Applications

TAPAS is designed to support:

- Urban planning authorities
- Municipal corporations
- Smart city initiatives
- Climate adaptation researchers
- Environmental sustainability organisations
- Urban infrastructure planners
- Sustainable development projects

---

## 🌱 Sustainable Development Goals

<div align="center">

![SDG 3](https://img.shields.io/badge/SDG_3-Good_Health_and_Wellbeing-4C9F38?style=for-the-badge)

![SDG 11](https://img.shields.io/badge/SDG_11-Sustainable_Cities_and_Communities-F99D26?style=for-the-badge)

![SDG 13](https://img.shields.io/badge/SDG_13-Climate_Action-3F7E44?style=for-the-badge)

</div>

TAPAS supports sustainable urban development through evidence-based climate adaptation and urban heat mitigation planning.

---

## 🔮 Future Scope

- Expansion of validated city-specific machine learning models
- Integration of additional satellite and meteorological observations
- Higher-resolution urban heat analysis
- Ground-level sensor and IoT integration
- Urban heat forecasting
- Advanced intervention suitability assessment
- Field validation of cooling intervention estimates
- Integration with municipal planning workflows

---

## 🔬 Scientific Transparency

TAPAS analyses **land surface temperature**, which is distinct from near-surface air temperature.

Cooling simulations and optimised intervention portfolios represent conditional planning estimates based on available evidence and modelling assumptions. They support decision-making and field investigation rather than guaranteed real-world temperature reductions.

---

<div align="center">

## TAPAS

**From Satellite Observations to Sustainable Urban Decisions**

*Building cooler, smarter and more sustainable cities through Artificial Intelligence and Geospatial Science.*

⭐ Star this repository if you find this project useful.

</div>
