# ShopMate AI 🛍️

### AI-Powered E-Commerce Product Recommendation Assistant

ShopMate AI is an intelligent shopping assistant that helps users discover, filter, compare, and choose electronic products through natural-language conversations.

Instead of manually browsing hundreds of products and comparing specifications, users can describe what they need, mention their budget, specify preferred brands, and receive relevant product recommendations with AI-generated explanations.

The application combines a **Groq-powered Large Language Model (LLM)** with a Python-based product recommendation engine to provide conversational shopping assistance backed by a structured product catalogue.

---

## ✨ Key Features

### 🤖 AI-Powered Conversational Shopping
- Understands natural-language shopping requests.
- Supports conversational follow-up questions.
- Identifies product categories, brands, budgets, and preferences.
- Provides contextual product explanations.
- Uses conversation history to maintain shopping context.

### 🎯 Intelligent Product Recommendations
- Recommends products based on user requirements.
- Uses TF-IDF and cosine similarity for product relevance.
- Considers product specifications and intended use cases.
- Supports hardware-related preferences such as RAM, storage, processors, and GPUs.
- Prioritizes relevant products instead of returning arbitrary catalogue results.

### 💰 Budget-Based Filtering
- Supports maximum budget filtering.
- Supports minimum and maximum budget ranges.
- Understands natural-language budget expressions such as:
  - `Laptops under ₹50,000`
  - `Smartphones between ₹20k and ₹40k`
  - `Earbuds below ₹5,000`
  - `Headphones from ₹5,000 to ₹15,000`

### 🔍 Product Discovery
- Search by product category.
- Filter by brand.
- Filter by budget.
- Consider ratings and availability.
- Display product specifications and key features.

### ⚖️ Product Comparison
- Select products for comparison.
- Compare multiple products side by side.
- Review differences in price, specifications, ratings, and features.
- Ask the AI to identify the better product.
- Receive a final recommendation based on the selected products without replacing the existing comparison context.

### 💬 Chat Management
- Start new conversations.
- Maintain recent chat history within the application.
- Automatically display conversations after the user starts interacting.
- Save products for later reference.

### 🎨 User Interface
- Custom-built responsive interface.
- Chat-first shopping experience.
- Product cards with specifications and ratings.
- Comparison workspace.
- Dark mode support.
- Clean and minimal interface.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| AI / LLM | Groq API |
| LLM Model | `openai/gpt-oss-20b` |
| Recommendation Engine | TF-IDF, Cosine Similarity |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| API Server | Uvicorn |
| Data Source | CSV Product Catalogue |
| Testing | Pytest |
| Deployment | Vercel |

---

## 🏗️ System Architecture

ShopMate AI follows a client-server architecture in which the frontend communicates with the FastAPI backend through REST API endpoints.

```text
                  USER
                    |
                    v
          +--------------------+
          |   Custom Frontend  |
          |   HTML / CSS / JS  |
          +--------------------+
                    |
                    | REST API Requests
                    v
          +--------------------+
          |    FastAPI API     |
          |                    |
          |  Chat Processing   |
          |  Request Handling  |
          |  Context Management|
          +--------------------+
                    |
          +---------+----------+
          |                    |
          v                    v
 +------------------+  +------------------+
 |  Groq LLM Service|  | Product Service  |
 |                  |  |                  |
 | Intent Analysis  |  | Catalogue Loading|
 | Response         |  | Filtering         |
 | Generation       |  | Price Validation  |
 | Contextual QA    |  | Product Retrieval |
 +------------------+  +------------------+
                              |
                              v
                    +--------------------+
                    | Recommendation     |
                    | Engine             |
                    |                    |
                    | TF-IDF             |
                    | Cosine Similarity  |
                    | Preference Matching|
                    | Product Ranking    |
                    +--------------------+
                              |
                              v
                    +--------------------+
                    |  Product Catalogue |
                    |     products.csv   |
                    +--------------------+
```

### How It Works

1. The user submits a shopping request through the frontend.
2. The frontend sends the request and relevant conversation context to FastAPI.
3. The backend identifies the requested category, brand, budget, and other constraints.
4. The product service retrieves relevant catalogue records.
5. The recommendation engine evaluates product relevance and ranks suitable results.
6. Groq generates a conversational response using the available product information.
7. FastAPI returns the response and structured product data.
8. The frontend displays the response, product cards, and comparison information.

**Important:** Product information and prices are retrieved from the project's catalogue. The LLM is used to interpret requests and generate explanations; it is not treated as the source of product specifications or prices.

---

## 📁 Project Structure

```text
AI_ECOMMERCE_ASSISTANT/
│
├── public/
│   └── index.html
│
├── data/
│   ├── raw/
│   │   └── products.csv
│   │
│   └── processed/
│
├── tests/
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
├── api.py
├── app.py
├── product_service.py
├── recommendation.py
├── llm_service.py
├── config.py
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

*The structure above describes the main application files and development scripts. Additional files may exist in the repository.*

---

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/AI_ECOMMERCE_ASSISTANT.git
```

Navigate into the project directory:

```bash
cd AI_ECOMMERCE_ASSISTANT
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

Add the following configuration:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Obtain your API key through the Groq developer platform:

https://console.groq.com/

**Never commit your actual `.env` file or expose your API key in the frontend.**

### 5. Run the Application

Start the backend:

```bash
python app.py
```

The application will be available at:

**Frontend:**

http://localhost:8000

**API Documentation:**

http://localhost:8000/docs

**API Health Check:**

http://localhost:8000/api/health

---

## 🔌 API Endpoints

The FastAPI backend provides the following endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check backend availability |
| GET | `/api/products` | Retrieve and filter catalogue products |
| POST | `/api/chat` | Process conversational shopping requests |
| POST | `/api/qa` | Answer contextual product questions |
| GET | `/` | Serve the frontend application |

### Example: Health Check

```http
GET /api/health
```

### Example: Product Retrieval

```http
GET /api/products?category=Laptop
```

### Example: Chat Request

```json
{
  "prompt": "Show me Dell laptops under 100000",
  "category": "Laptop",
  "max_budget": 100000
}
```

The chat endpoint returns a conversational response along with structured product information for frontend rendering.

For complete request and response schemas, use the automatically generated Swagger documentation at `/docs`.

---

## 🧠 Recommendation Engine

ShopMate AI combines traditional information retrieval techniques with generative AI.

### TF-IDF Vectorization

The recommendation engine uses TF-IDF to represent product descriptions and specifications as numerical feature vectors.

The product text includes relevant information such as:

- Product name
- Brand
- Category
- Specifications
- Key features
- Intended use cases

### Cosine Similarity

Cosine similarity evaluates how closely a product matches the user's shopping requirements.

Products with stronger relevance are prioritized in the recommendation results.

### Structured Preference Matching

In addition to textual similarity, the system considers structured product requirements, including:

- RAM capacity
- Storage capacity
- Processor requirements
- GPU requirements
- Product category
- Budget constraints
- Brand preferences
- Intended usage

### Product Ranking

The recommendation system combines relevance and product constraints to rank suitable catalogue entries.

This hybrid approach helps ensure that recommendations are not based exclusively on LLM-generated guesses.

---

## 🧪 Testing and Evaluation

The project uses Pytest for automated testing.

Run the complete test suite:

```bash
python -m pytest -q
```

Development testing has covered:

- Product catalogue loading.
- Category detection and filtering.
- Brand filtering.
- Budget filtering.
- Budget range handling.
- Product recommendation ranking.
- RAM and storage requirements.
- Product retrieval.
- Natural-language request handling.
- Comparison functionality.
- API integration.

The previously recorded test suite result was:

```text
68 passed
```

Run the command against the latest version to verify the current result.

The API can also be manually tested through:

```text
http://localhost:8000/docs
```

---

## 🔐 Responsible AI, Privacy and Safety

ShopMate AI follows several important principles:

- Product recommendations are grounded in the available product catalogue.
- Product specifications and prices should not be fabricated by the LLM.
- User requests are processed through the application backend.
- API credentials are stored in environment variables.
- Sensitive API keys must never be exposed in frontend JavaScript or public repositories.
- Product availability and prices represent catalogue data and may differ from actual retailer listings.
- AI-generated recommendations should be treated as decision-support information rather than guaranteed purchasing advice.

---

## 🚀 Deployment

The application has been deployed using Vercel.

For deployment, ensure that:

1. The frontend is served from the correct application entry point.
2. API requests point to the correct backend address.
3. Required environment variables are configured in the deployment environment.
4. The product catalogue is included and accessible to the backend.
5. The Groq API key is configured securely.
6. The deployed application is tested after each relevant update.

When changes are pushed to the connected GitHub deployment repository, the deployment platform can rebuild the application automatically according to its configured deployment settings.

---

## ⚠️ Current Limitations

- Recommendations are limited to products available in the catalogue.
- Product prices and ratings are catalogue snapshots, not guaranteed live retailer data.
- Recommendation quality depends on the completeness and accuracy of product specifications.
- LLM responses depend on the availability of the Groq API.
- The application currently focuses on four primary product categories: laptops, smartphones, headphones, and earbuds.
- Product catalogue expansion and additional data sources can improve recommendation coverage.

---

## 🔮 Future Improvements

Potential improvements for future versions include:

- Integration with live retailer product APIs.
- Automated catalogue updates.
- More advanced semantic search and retrieval.
- Personalized recommendations based on user preferences.
- Product review sentiment analysis.
- Improved recommendation evaluation metrics.
- Additional product categories.
- More extensive automated integration testing.
- Enhanced accessibility and mobile responsiveness.

---

## 👨‍💻 Project Information

**Project Name:** ShopMate AI

**Project Type:** AI-Based E-Commerce Product Recommendation Assistant

**Primary Language:** Python

**AI Integration:** Groq API

**Backend Framework:** FastAPI

**Frontend:** HTML, CSS and JavaScript

**Recommendation Approach:** TF-IDF, Cosine Similarity and Structured Preference Matching

---

<div align="center">

# ShopMate AI

**Smarter Shopping. Powered by AI.**

Built with Python, FastAPI, Groq and Machine Learning.

</div>
