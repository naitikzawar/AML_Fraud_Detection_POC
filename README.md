# AML & Fraud Detection System for Online Casinos

A comprehensive Anti-Money Laundering (AML) and fraud detection system designed for online casino platforms. This project demonstrates how AI/ML models can assist in automating withdrawal approvals while maintaining compliance and reducing manual review time.

## 📁 Project Structure

```
AML Dataset/
├── FraudUsers/              # Fraudulent user behavior simulation
├── LegitUsers/              # Legitimate user behavior simulation
├── stimulator/              # Advanced casino transaction simulator
├── training/                # Model training and inference scripts
├── aml_portal/              # Web-based POC portal
│   ├── backend/             # FastAPI backend
│   └── frontend/            # React frontend
└── README.md
```

---

## 📂 Folder Descriptions

### 1. **FraudUsers/** - Fraudulent User Data Generation
Contains scripts to simulate fraudulent user behavior patterns.

**Script:**
- `casino_simulator_fraud.py` - Generates synthetic fraudulent user data with patterns like money laundering, bonus abuse, and rapid deposit-withdrawal cycles.

**Outputs:**
- `accounts_fraud.json/csv` - Fraudulent user account summaries
- `transactions_fraud.json/csv` - Fraudulent deposit/withdrawal transactions
- `bets_fraud.jsonl/csv` - Fraudulent betting patterns

---

### 2. **LegitUsers/** - Legitimate User Data Generation
Contains scripts to simulate legitimate user behavior patterns.

**Script:**
- `casino_simulator_legit.py` - Generates synthetic legitimate user data with realistic betting patterns, deposits, and withdrawals.

**Outputs:**
- `accounts_legit.json/csv` - Legitimate user account summaries
- `transactions_legit.json/csv` - Legitimate deposit/withdrawal transactions
- `bets_legit.jsonl/csv` - Legitimate betting patterns

---

### 3. **stimulator/** - Advanced Casino Simulator
Contains an advanced simulator with behavior-driven fraud scoring.

**Script:**
- `casino_simulator.py` - Comprehensive casino simulator with built-in risk scoring engine that analyzes transactional patterns, identity markers, betting behavior, and compliance factors.

**Outputs:**
- `accounts.json` - User accounts with risk scores and triggered rules
- `transactions.json/csv` - Annotated transactions with risk levels
- `bets.jsonl/csv` - Annotated bets with risk assessments

---

### 4. **training/** - Model Training & Inference
Contains scripts for training the AML/fraud detection model and running inference.

**Scripts:**
- `casino_fraud_model_train.py` - Trains a Random Forest classifier on labeled fraud/legit data
- `casino_model_inference.py` - Runs batch inference on unlabeled data
- `casino_simulator_mixed_unlabeled.py` - Generates mixed (fraud + legit) unlabeled dataset for testing
- `realtime_fraud_alerts.py` - Streams transactions through the model and sends Telegram alerts for detected fraud

**Outputs:**
- `trained_model.pkl` - Serialized trained model
- `casino_transactions_unlabeled.json` - Mixed unlabeled test dataset

---

### 5. **aml_portal/** - Web-Based POC Portal
A full-stack web application demonstrating real-time fraud detection and withdrawal approval workflow.

#### **Backend** (`aml_portal/backend/`)
FastAPI-based REST API with WebSocket support.

**Files:**
- `main.py` - FastAPI application with REST endpoints and WebSocket for real-time streaming
- `model_utils.py` - Model loading and feature extraction utilities
- `simulation.py` - Transaction simulation manager with Telegram alert integration
- `requirements.txt` - Python dependencies

#### **Frontend** (`aml_portal/frontend/`)
React + Vite application with Tailwind CSS.

**Key Components:**
- `App.jsx` - Main application layout
- `LiveTransactionFeed.jsx` - Real-time transaction stream display
- `ReviewDashboard.jsx` - Flagged transactions review interface
- `UserDetail.jsx` - Detailed user investigation modal

---

## 🚀 Getting Started

### Prerequisites
- **Python 3.8+**
- **Node.js 16+**
- **npm or yarn**

---

## 📊 Data Generation Workflow

### Step 1: Generate Labeled Data

Generate fraudulent user data:
```bash
cd "FraudUsers"
python casino_simulator_fraud.py
```

Generate legitimate user data:
```bash
cd "LegitUsers"
python casino_simulator_legit.py
```

### Step 2: Train the Model

Combine the labeled data and train the fraud detection model:
```bash
cd training
python casino_fraud_model_train.py
```

This will:
- Load fraud and legit datasets
- Extract features (deposit patterns, betting behavior, withdrawal ratios, etc.)
- Train a Random Forest classifier
- Save the model as `trained_model.pkl`

### Step 3: Generate Unlabeled Test Data

Create a mixed dataset (fraud + legit) without labels for testing:
```bash
cd training
python casino_simulator_mixed_unlabeled.py
```

This generates `casino_transactions_unlabeled.json` with 60 legit + 10 fraud users.

### Step 4: Test the Model

Run inference on the unlabeled dataset:
```bash
cd training
python casino_model_inference.py
```

Or stream transactions with real-time Telegram alerts:
```bash
python realtime_fraud_alerts.py
```

---

## 🌐 AML Portal Setup

### Backend Setup

1. Navigate to backend directory:
```bash
cd aml_portal/backend
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Copy the trained model and unlabeled data (should already be there):
```bash
# Ensure these files exist:
# - trained_model.pkl
# - casino_transactions_unlabeled.json
```

4. Start the backend server:
```bash
python -m uvicorn main:app --reload
```

Backend will run at `http://localhost:8000`

---

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd aml_portal/frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

Frontend will run at `http://localhost:5173` (or next available port)

---

## 🎯 Using the Portal

1. **Start the Backend** (as shown above)
2. **Start the Frontend** (as shown above)
3. Open `http://localhost:5173` in your browser
4. Click **"Start Simulation"** to begin streaming withdrawal requests
5. **Green transactions** = Auto-approved (legit)
6. **Red transactions** = Flagged for review (suspicious)
7. Click **"Review"** on flagged transactions to see detailed analysis
8. **Approve** or **Reject** after manual review

### Telegram Alerts
When a high-probability fraud is detected, an alert is automatically sent to the configured Telegram channel with:
- User ID
- Country
- Deposit/Withdrawal amounts
- Fraud probability
- Betting patterns

---

## 📦 Installation Summary

### Python Dependencies
```bash
# For data generation and model training
pip install pandas numpy scikit-learn joblib requests
```

### Backend Dependencies
```bash
cd aml_portal/backend
pip install -r requirements.txt
# Includes: fastapi, uvicorn, pandas, scikit-learn, joblib, numpy
```

### Frontend Dependencies
```bash
cd aml_portal/frontend
npm install
# Includes: react, vite, tailwindcss, axios, framer-motion, lucide-react, etc.
```

---

## 🔄 Pushing to GitHub

### Initialize Git Repository
```bash
cd "d:/AML Dataset"
git init
```

### Create `.gitignore`
```bash
# Create .gitignore file
cat > .gitignore << EOL
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
*.egg-info/
dist/
build/

# Node
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.pnpm-debug.log*
dist/
.vite/

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Data files (optional - uncomment if you don't want to push large datasets)
# *.json
# *.csv
# *.jsonl
# *.pkl
EOL
```

### Add and Commit Files
```bash
git add .
git commit -m "Initial commit: AML Fraud Detection System"
```

### Create GitHub Repository
1. Go to [GitHub](https://github.com)
2. Click **"New Repository"**
3. Name it (e.g., `aml-fraud-detection`)
4. **Do NOT** initialize with README (you already have one)
5. Click **"Create Repository"**

### Push to GitHub
```bash
# Replace <username> with your GitHub username
# Replace <repository-name> with your repo name
git remote add origin https://github.com/<username>/<repository-name>.git
git branch -M main
git push -u origin main
```

---

## 🎓 Key Features

### Model Features
- **Transactional Patterns**: Deposit frequency, withdrawal timing, bet-to-deposit ratios
- **Betting Behavior**: Win rates, bet variance, game preferences
- **Identity Markers**: KYC status, IP analysis, device fingerprinting
- **Compliance Checks**: AML thresholds, bonus abuse detection

### Portal Features
- **Real-time Streaming**: Live transaction feed via WebSocket
- **Risk-based Coloring**: Visual indicators for fraud probability
- **Telegram Integration**: Instant alerts for high-risk transactions
- **Manual Review**: Human-in-the-loop for final approval/rejection
- **Responsive UI**: Dark-themed, Betway-inspired design

---

## 📝 License

This project is for educational and demonstration purposes.

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

## 📧 Contact

For questions or collaboration, please open an issue on GitHub.

---

## 🙏 Acknowledgments

- Inspired by real-world AML compliance challenges in the online gaming industry
- Built with modern web technologies and machine learning best practices
