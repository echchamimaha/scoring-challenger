# Credit Eligibility & Explainable AI Platform — Al Barid Bank <img width="612" height="161" alt="image" src="https://github.com/user-attachments/assets/c2acdb6f-1b03-4dd7-a17c-e5547a0a6878" />

**An end-to-end Machine Learning and Generative AI platform for explainable credit eligibility assessment.**
<img width="1413" height="707" alt="image" src="https://github.com/user-attachments/assets/7aa0af03-ce7a-4723-8d23-675dac7cb691" />


<p align="center">
  <img src="images/pfe-client.webp" alt="Customer Portal" width="800"/>
</p>

<p align="center">
  <strong>Data Science · Credit Risk Modeling · Explainable AI · RAG · LLM · Banking Decision Support</strong>
</p>

---

## 1. Project Overview

This project was developed as part of my Final-Year Project (PFE) in Data Science & Artificial Intelligence, within the Information Systems Department of **Al Barid Bank**, from February 9 to July 1, 2026.

The objective was to design and implement an intelligent credit eligibility platform combining **Machine Learning, business decision rules, Explainable AI and Generative AI** to support the credit assessment process.

Traditional credit assessment processes can be difficult to interpret, especially when customers and banking advisors need to understand why an application receives a particular decision.

The platform addresses this challenge through a multi-layered decision-support approach:

- A Machine Learning model estimates the applicant's credit default risk.
- A business rules engine evaluates eligibility according to banking criteria.
- An official rating framework is incorporated into the decision process.
- SHAP translates model predictions into understandable explanations.
- A multilingual RAG assistant provides contextual answers to customers and banking advisors.

The platform produces three decision outcomes:

| Decision | Description |
|---|---|
| **APPROVED** | The application satisfies the required eligibility conditions. |
| **ALERT** | The application requires additional attention or review. |
| **REJECTED** | The application does not satisfy the required decision criteria. |
<img width="1033" height="601" alt="image" src="https://github.com/user-attachments/assets/4b500c53-976e-41d3-9850-637f70fc62c8" />

EXEMPLE OF REJECTED DECISION :
<img width="1012" height="495" alt="image" src="https://github.com/user-attachments/assets/292341d0-988d-41e5-af47-f36622b30835" />


The objective is not to replace banking experts, but to provide a more structured, explainable and consistent decision-support process.

## 2. Project at a Glance

| Component | Details |
|---|---|
| Organization | Al Barid Bank |
| Department | Information Systems Department (DSI) |
| Project type | Final-Year Project (PFE) |
| Duration | February 9 – July 1, 2026 |
| Domain | Banking, Credit Risk & Financial Services |
| Machine Learning | LightGBM |
| Explainability | SHAP |
| Generative AI | Llama 3.3 70B |
| RAG framework | ChromaDB |
| OCR | Tesseract |
| Application | Streamlit |
| Languages | French, Arabic, Moroccan Darija, English |

## 3. Data Understanding & Preparation

### Dataset

The Machine Learning pipeline is based on the publicly available **Home Credit Default Risk** dataset.

| Dataset characteristic | Value |
|---|---:|
| Initial observations | 307,511 |
| Initial variables | 122 |
| Default rate | Approximately 8.07% |
| Non-default rate | Approximately 91.93% |

No confidential or real Al Barid Bank customer data was used.

### Business-oriented feature engineering

Rather than using all available variables without distinction, the project involved analyzing the official rating frameworks and identifying variables relevant to the bank's credit assessment logic.

The feature engineering process focused on transforming raw financial and customer information into meaningful indicators, including:

- Financial risk indicators.
- Customer profile stability.
- Employment and professional stability.
- Credit amount and repayment duration.
- Debt-to-income exposure.
- Eligibility and warning indicators.

The objective was to move from a generic public dataset toward a structured dataset whose variables reflect the business logic of credit assessment.

### Data preparation pipeline

The preparation workflow included:

1. Data quality assessment and exploratory analysis.
2. Missing-value treatment.
3. Data cleaning and transformation.
4. Business-oriented feature engineering.
5. Feature selection and encoding.
6. Stratified train/test splitting.
7. Class imbalance analysis and treatment.

## 4. Machine Learning & Credit Risk Modeling

### Model comparison

Several algorithms and imbalance-management strategies were evaluated to identify a suitable approach for credit default prediction.

The experimental process included:

- Comparison of five Machine Learning algorithms.
- Evaluation of two class-imbalance strategies.
- Stratified cross-validation.
- Model performance analysis.
- Decision-threshold optimization.

### Class imbalance management

One of the main challenges was the significant imbalance between default and non-default applications.

The dataset contained approximately:

- 8.07% default cases.
- 91.93% non-default cases.

Two approaches were considered:

**1. Class weighting**

The model assigns greater importance to the minority class during training, without artificially generating new observations.

**2. SMOTENC**

A synthetic oversampling technique designed for datasets containing numerical and categorical variables.

SMOTENC was evaluated but ultimately ruled out for the selected modeling approach after a significant generalization gap was observed:

| Evaluation | AUC |
|---|---:|
| Cross-validation | Approximately 0.91 |
| Test set | Approximately 0.75 |

This difference indicated potential overfitting and insufficient generalization.

The project therefore favored a more reliable approach based on class weighting rather than selecting a model solely because of a higher training or validation score.

### Final model: LightGBM

LightGBM was selected as the final scoring algorithm based on the comparative evaluation.

**Final test performance**

| Metric | Result |
|---|---:|
| ROC-AUC | **0.7626** |
| Recall | **61.01%** |
| Classification threshold | **0.55** |

The threshold was adjusted to balance the model's ability to identify default cases against the overall classification behavior.

The ROC-AUC measures the model's ability to distinguish between default and non-default profiles, while recall measures the proportion of actual default cases correctly identified.

These results are experimental results obtained using a public dataset; they do not represent production performance or validated results on Al Barid Bank customer portfolios.
<img width="1070" height="706" alt="image" src="https://github.com/user-attachments/assets/a6b1b704-33cb-458b-bc00-1e727ff2d937" />


## 5. Banking Decision Engine

The platform does not rely exclusively on the Machine Learning prediction.

A separate decision layer combines the model's risk assessment with business eligibility criteria and the official rating framework.

This separation is important: **predicting default risk and determining credit eligibility are related, but they are not the same task.**

The decision process incorporates:

- Predicted credit risk.
- Official rating information.
- Financial eligibility criteria.
- Debt-to-income exposure.
- Customer profile stability.
- Credit-specific business rules.
### The user has to complete the form :


### Examples of business constraints

The implemented business logic includes criteria such as:

| Criterion | Example of implemented rule |
|---|---|
| Debt-to-income ratio — consumer credit | Maximum 50% |
| Debt-to-income ratio — real estate credit | Maximum 40% |
| Consumer credit age conditions | Age between 20 and 70 |
| Employment seniority | Minimum 12 months |
| Age at final repayment | Maximum 60 years for the applicable rule |

These are project-level business rules and should be interpreted according to the relevant credit product and eligibility framework.

The final engine combines the different assessment layers to produce an APPROVED, ALERT or REJECTED outcome.

## 6. Explainable AI — SHAP

A credit decision should not be a black box.

The platform integrates **SHAP (SHapley Additive exPlanations)** to identify and quantify the contribution of individual features to a model prediction.

The objective is to make the scoring process more transparent for both customers and banking advisors.
<img width="1067" height="669" alt="image" src="https://github.com/user-attachments/assets/2102c0d1-ee37-4c3d-a6d8-ca7f716c4ec2" />
<img width="909" height="504" alt="image" src="https://github.com/user-attachments/assets/e4c99edd-59df-45d0-9115-8588feb6c045" />


### Explainability capabilities

The system provides:

- Identification of the main factors influencing a prediction.
- Positive and negative feature contributions.
- Ranking of the most influential variables.
- Natural-language explanations adapted to the decision context.

Examples of influential factors include:

- Bureau-related credit indicators.
- Credit amount.
- Repayment duration.
- Financial exposure.
- Customer profile characteristics.
- <img width="1002" height="570" alt="image" src="https://github.com/user-attachments/assets/e0d7596c-6ff4-465d-8d46-8fb620d2ceff" />


SHAP values are translated into contextual explanations rather than being displayed only as technical numerical outputs.

This helps users understand not only the decision outcome, but also the factors that contributed to the model's assessment.

## 7. Generative AI & RAG Assistant

The project also includes a Retrieval-Augmented Generation (RAG) assistant designed to provide contextual banking information and support interactions with customers and advisors.

### Architecture

The assistant combines:

| Component | Technology |
|---|---|
| Large Language Model | Llama 3.3 70B |
| Vector Database | ChromaDB |
| Document extraction | PyPDF2 |
| OCR | Tesseract |
| Language processing | Multilingual processing |
| Application interface | Streamlit |

The knowledge base is built from approximately **70 reference documents and sources**.

These sources are processed, extracted, indexed and made available to the retrieval system.

### RAG workflow

1. **Document ingestion:** banking reference documents are collected.
2. **Text extraction:** PDF content is extracted, with OCR used for scanned documents.
3. **Preprocessing:** extracted content is cleaned and prepared.
4. **Chunking:** documents are divided into searchable segments.
5. **Embedding and indexing:** content is stored in ChromaDB.
6. **Retrieval:** relevant information is retrieved according to the user's question.
7. **Generation:** Llama 3.3 70B generates a contextual response using the retrieved information.
8. <img width="604" height="417" alt="image" src="https://github.com/user-attachments/assets/b71d34f5-cd50-4c01-8f16-2ea7fb3693e1" />


### Multilingual capabilities

The assistant supports four interaction languages:

- French.
- Arabic.
- Moroccan Darija.
- English.

### Customer assistant

The customer-facing assistant supports questions related to:

- Credit eligibility.
- Credit application requirements.
- Required supporting documents.
- Understanding an eligibility decision.
- SHAP-based explanations.
- Financial indicators and debt-to-income exposure.
- Improving an applicant's financial profile.
- Credit-related guidance and frequently asked questions.

### Banking advisor assistant

The advisor-facing assistant is designed to support internal interactions by providing contextual information and explanations that can help advisors understand the platform's outputs.

The assistant is intended to complement the scoring engine and reference documentation, not independently approve or reject credit applications.

## 8. Application Architecture & User Interfaces

The platform is implemented using Streamlit and organized around two main portals, complemented by a monitoring dashboard.

### Customer Portal


<p align="center">
  <img src="images/pfe-client.webp" alt="Customer Portal" width="850"/>
</p>

The customer portal provides an interface for entering application information, consulting eligibility results and understanding the decision.

Main capabilities:

- Credit application information.
- Eligibility assessment.
- Decision visualization.
- Personalized decision explanations.
- SHAP-based interpretation.
- Multilingual AI assistant.

### Banking Advisor Portal

<img width="500" height="300" alt="image" src="https://github.com/user-attachments/assets/7b23a8de-c861-414b-8c58-665882f7c0a0" />



<p align="center">
  <img src="images/pfe-conseiller.webp" alt="Banking Advisor Portal" width="850"/>
</p>

The advisor portal provides access to the assessment workflow and supporting information.

Main capabilities:

- Credit application assessment.
- Risk score consultation.
- Official rating integration.
- Business-rule evaluation.
- Decision explanations.
- Advisor-oriented AI assistant.

### Explainable Decision Interface

<p align="center">
  <img src="images/pfe-refus.webp" alt="Explainable Credit Decision" width="850"/>
</p>

The results interface presents the decision and its associated explanations in a human-readable format.
<img width="500" height="600" alt="image" src="https://github.com/user-attachments/assets/75482d71-2f7b-424b-b5d1-b231755e1b6b" />


### Monitoring Dashboard

The platform also includes a monitoring dashboard intended to provide visibility into scoring activity and model-related indicators.
<img width="500" height="500" alt="image" src="https://github.com/user-attachments/assets/4b805573-f420-441f-99e4-0a0ef9624af7" />


## 9. Technical Architecture

The project is structured around interconnected components:

```text
                 CREDIT ELIGIBILITY PLATFORM
                              |
              +---------------+---------------+
              |                               |
        CUSTOMER PORTAL                 ADVISOR PORTAL
              |                               |
              +---------------+---------------+
                              |
                     APPLICATION LAYER
                              |
              +---------------+---------------+
              |               |               |
         ML SCORING       BUSINESS RULES    OFFICIAL RATING
              |               |               |
              +---------------+---------------+
                              |
                     DECISION ENGINE
                              |
                APPROVED / ALERT / REJECTED
                              |
                  SHAP EXPLAINABILITY
                              |
                 NATURAL-LANGUAGE OUTPUT
                              |
                  MULTILINGUAL RAG AI
                              |
                  Llama 3.3 70B + ChromaDB
```

## 10. Technology Stack

| Area | Technologies |
|---|---|
| Programming language | Python |
| Data processing | Pandas, NumPy |
| Machine Learning | LightGBM, Scikit-learn |
| Model evaluation | ROC-AUC, Recall, Cross-validation |
| Imbalance handling | Class weighting, SMOTENC evaluation |
| Explainable AI | SHAP |
| Generative AI | Llama 3.3 70B |
| RAG | ChromaDB |
| Document processing | PyPDF2 |
| OCR | Tesseract |

## 11. need somthing ? or want to run it :

Questions, a bigger or cleaner version of the dataset, the Colab notebook, a trained model for another classroom setup — just email me: 
echchamimaha2@gmail.com
