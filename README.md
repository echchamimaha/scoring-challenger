# Credit Eligibility Platform — Al Barid Bank

Final-year project (PFE) in Data Science & AI, Al Barid Bank, Information Systems Department (Feb 9 – Jul 1, 2026).

## Overview
A platform that supports credit-application decisions while meeting Bank Al-Maghrib's transparency requirements. Each decision combines a Machine Learning score with the official rating, and is explained in natural language for customers and advisors.

## Data
- Public Home Credit Default Risk dataset: 307,511 observations, 122 variables.
- Business variables aligned with the bank's rating grid.
- No real customer data is used.

## Approach
1. Analysis of the official rating frameworks with business experts.
2. Data preparation and feature engineering.
3. Comparison of 5 algorithms and 2 class-imbalance strategies.
4. SMOTENC ruled out after overfitting was detected (cross-validation AUC 0.91 vs 0.75 on the test set).
5. LightGBM selected.
6. APPROVED / ALERT / REJECTED decision combining the ML score and the official rating.

## Results
| Metric | Value |
|---|---|
| ROC-AUC (test) | 0.7626 |
| Recall (threshold 0.55) | 61.01% |

## Explainability
SHAP values are translated into natural language so that customers and advisors understand every decision.

## RAG assistant
Four-language assistant (French, Arabic, Darija, English) built with Llama 3.3 70B, ChromaDB and Tesseract OCR, based on 70 sources.

## Platform
Streamlit application with two portals: customer and advisor [+ monitoring dashboard].

## Tech stack
Python · LightGBM · SHAP · Llama 3.3 70B · ChromaDB · Tesseract OCR · Streamlit

## How to run
[Add the exact commands: install requirements, then launch the app.]

## Screenshots
![Customer portal](images/pfe-client.webp)
![Advisor portal](images/pfe-conseiller.webp)
![Explained decision](images/pfe-refus.webp)
