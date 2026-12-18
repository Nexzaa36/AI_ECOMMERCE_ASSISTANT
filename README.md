# 🛍️ ShopMate AI

### Intelligent Conversational E-Commerce Product Recommendation System

ShopMate AI is a Python-based conversational product recommendation system that helps users discover products based on their needs, preferences, budgets and technical requirements.

Instead of relying on traditional keyword-based product searches, ShopMate AI uses Natural Language Processing techniques, TF-IDF vectorization and cosine similarity to identify relevant products from a structured product catalogue.

The application provides an interactive shopping experience through a Streamlit interface.

---

## ✨ Key Features

- **Natural Language Product Search** – Search for products using conversational queries.
- **Intelligent Product Recommendations** – Uses TF-IDF and cosine similarity to calculate product relevance.
- **Budget-Based Filtering** – Supports maximum budgets and price ranges.
- **Hardware Requirement Matching** – Filters products based on RAM, storage, processors and GPU requirements where supported.
- **Use-Case Based Recommendations** – Considers intended usage when ranking suitable products.
- **Recommendation Ranking** – Combines similarity, use-case suitability and hardware suitability scores.
- **Recommendation Diversity** – Uses Maximum Marginal Relevance (MMR) to improve result diversity.
- **Interactive User Interface** – Built using Streamlit.
- **Automated Testing** – Includes a pytest test suite.

---

## 🛒 Supported Product Categories

The local development catalogue contains 300 products.

| Category | Products |
|---|---:|
| Headphones | 75 |
| Earbuds | 75 |
| Smartphones | 75 |
| Laptops | 75 |
| **Total** | **300** |

---

## 🧠 How the Recommendation Engine Works

ShopMate AI combines text similarity, structured filtering and preference-based ranking.

### 1. Natural Language Query Processing
Extracts relevant information from user queries, including:
- Product category
- Budget and price range
- Minimum hardware requirements
- Processor and GPU preferences
- Intended use case

### 2. TF-IDF Vectorization
Converts product descriptions and relevant catalogue fields into numerical representations using Term Frequency–Inverse Document Frequency.

### 3. Cosine Similarity
Measures the similarity between the user's query and product representations to identify relevant products.

### 4. Structured Requirement Filtering
Applies additional constraints such as:
- Minimum RAM
- Storage capacity
- Processor requirements
- GPU requirements
- Budget restrictions

### 5. Preference-Based Scoring
When use-case preferences are detected, recommendation ranking combines:

- Text similarity score
- Use-case suitability score
- Hardware suitability score

### 6. Maximum Marginal Relevance
Uses MMR to balance relevance and diversity in the final recommendations.

---

## 🏗️ Project Structure

```text
AI_ECOMMERCE_ASSISTANT/
│
├── app.py
├── ui.py
├── product_service.py
├── recommendation.py
├── config.py
│
├── scripts/
│   ├── audit_catalogue.py
│   ├── audit_electronics.py
│   ├── audit_false_products.py
│   ├── build_catalogue.py
│   ├── clean_electronics.py
│   ├── extract_brands.py
│   └── validate_staging.py
│
├── assets/
│   └── styles/
│       └── styles.css
│
├── data/
│   ├── raw/
│   │   └── products.csv
│   └── processed/
│
├── tests/
│
├── .devcontainer/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

**Note:** The actual product dataset is excluded from this repository.

---

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.10 or later
- pip
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Nexzaa36/AI_ECOMMERCE_ASSISTANT.git
```

```bash
cd AI_ECOMMERCE_ASSISTANT
```

### 2. Create a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv venv
```

### 3. Activate the Environment

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 5. Add the Product Dataset

The product dataset is intentionally not included in this repository.

To run the application, place your authorized product catalogue at:

```text
data/raw/products.csv
```

The CSV must follow the schema expected by the application.

### 6. Run the Application

```bash
streamlit run app.py
```

The application will open in your default browser.

---

## 🧪 Running Tests

ShopMate AI uses pytest for automated testing.

Run the complete test suite:

```bash
python -m pytest -q
```

**Latest recorded test result:**

```text
68 passed
```

---

## 💬 Example Queries

Try these queries in ShopMate AI:

**Budget-Based Search**
```text
Recommend earbuds under ₹5,000.
```

**Price Range Search**
```text
Show me smartphones between ₹20,000 and ₹35,000.
```

**Storage Requirement**
```text
Show me smartphones with at least 256GB storage.
```

**Hardware-Based Search**
```text
Recommend a laptop for programming with at least 16GB RAM.
```

---

## 🛠️ Technology Stack

| Technology | Usage |
|---|---|
| Python | Core application development |
| Streamlit | Interactive user interface |
| Pandas | Product catalogue processing |
| Scikit-learn | TF-IDF and cosine similarity |
| NumPy | Numerical operations |
| Pytest | Automated testing |

---

## 🔮 Future Enhancements

- Integration with a language model for more advanced conversational understanding.
- Live product catalogue and retailer API integration.
- Product comparison functionality.
- User accounts and saved shopping preferences.
- Personalized recommendation history.
- Public cloud deployment.

---

## ⚠️ Data Disclaimer

Product information and prices are obtained from the project's local product catalogue.

Prices, ratings and availability should not be interpreted as verified real-time retailer information.

The product dataset is excluded from this public repository.

---

## 👨‍💻 Author

**Ayush Joshi**

BCA Student | Software Developer

GitHub: [@Nexzaa36](https://github.com/Nexzaa36)

---

<p align="center">
  <b>ShopMate AI</b><br>
  Smarter Product Discovery. Better Shopping Decisions.
</p>
