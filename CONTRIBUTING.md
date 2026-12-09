# Contributing to Cloud Security Framework

Project: **An AI-Driven Framework for Cloud Misconfiguration Detection, API Threat Intelligence and Adaptive Security Governance**

## 1. Team Module Ownership

| Member | Branch | Responsibilities |
| :--- | :--- | :--- |
| **Member 1** | `feature/aws-scanner` | AWS collectors, AWS security configuration checks, AWS normalized findings, AWS scanner tests |
| **Member 2** | `feature/api-security` | API traffic monitoring, API feature extraction, XGBoost classifier, Isolation Forest detector, API normalized findings, API tests |
| **Member 3** | `feature/ai-intelligence` | Hybrid RAG, LLM integration, reranking & evidence verification, risk scoring, threat correlation, security knowledge graph, LangGraph agents, adaptive governance, final intelligence integration |

> **Schema Coordination Rule:** All three members must coordinate via Pull Request review before modifying the shared `FindingInput` schema (`intelligence/llm/response_schema.py`).

---

## 2. Branching Strategy

- **`main`**: Stable releases only. **Direct commits or pushes to `main` are prohibited.**
- **`integration`**: Shared development and integration branch. All feature branches merge here via Pull Requests.
- **Feature branches**:
  - `feature/aws-scanner` (Member 1)
  - `feature/api-security` (Member 2)
  - `feature/ai-intelligence` (Member 3)

---

## 3. Getting Started (All Members)

### Clone and switch to `integration`
```bash
git clone <YOUR_GITHUB_REPO_URL>
cd cloud_security
git checkout integration
```

### Set up Python environment
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Create or switch to your feature branch
- **Member 1:**
  ```bash
  git checkout -b feature/aws-scanner integration
  ```
- **Member 2:**
  ```bash
  git checkout -b feature/api-security integration
  ```
- **Member 3:**
  ```bash
  git checkout -b feature/ai-intelligence integration
  ```

---

## 4. Daily Workflow: Commit, Push & Pull Request

1. **Sync with `integration` before starting work:**
   ```bash
   git checkout integration
   git pull origin integration
   git checkout <your-feature-branch>
   git merge integration
   ```
2. **Run required checks before committing:**
   ```bash
   ruff check .
   PYTHONPATH=. pytest -m "not integration" -v
   ```
3. **Commit and push your feature branch:**
   ```bash
   git add <files>
   git commit -m "feat(<module>): <concise description>"
   git push -u origin <your-feature-branch>
   ```
4. **Open a Pull Request** targeting `integration` on GitHub and fill out `.github/pull_request_template.md`.

---

## 5. Resolving Merge Conflicts Safely

```bash
git checkout <your-feature-branch>
git fetch origin
git merge origin/integration
# Resolve conflicts in your editor, then verify:
ruff check .
PYTHONPATH=. pytest -m "not integration" -v
git add <resolved-files>
git commit -m "chore: resolve merge conflicts with integration"
git push
```
Never use `git push --force` on shared branches (`main` or `integration`).

---

## 6. Security Rules

- **Never commit credentials**, `.env` files, AWS access keys, tokens, passwords, or private keys.
- Use `.env.example` for placeholder configuration only.
- Do not commit local LLM weights or generated FAISS/BM25 binary indexes (`knowledge_base/indexes/`).
