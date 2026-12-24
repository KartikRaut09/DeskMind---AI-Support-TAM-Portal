# Phase 0 Audit Report – Baseline and Cleanup

Branch: `phase-0-baseline` (branched from `main` at `e0ee967`)

## 1. Inventory

Changes (`git status -s` before this report):

- Modified: `.env.example`, `DATA_SCHEMA.md`, `README.md`, `app/account_health.py`, `app/config.py`, `app/data.py`, `app/evaluation.py`, `app/main.py`, `app/retrieval.py`, `app/routing.py`, `app/schemas.py`, `app/streamlit_app.py`, `app/triage.py`, `docs/design_note.md`, `requirements.txt`, `tests/test_account_health.py`, `tests/test_evaluation.py`, `tests/test_retrieval.py`, `tests/test_triage.py`, `vercel.json`
- Deleted: `deskmind_ui.html` (SHA256 `F475AE9CC61B934A78CCE4717CC99F515408E565B6FA5A413AD6DF7D2046E5D8`, byte-for-byte identical to `index.html`)
- Added: `pyproject.toml`, `requirements-dev.txt`, `docs/audits/phase-0.md`

## 2. Findings and Fixes

| Finding | Fix |
| --- | --- |
| `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_BASE_URL` and legacy `OPENAI_API_KEY`/`OPENAI_MODEL` aliases across config, code, `.env.example`, and `README.md` | Replaced with `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` in `app/config.py`, `app/triage.py`, `app/account_health.py`, `app/main.py`, `app/streamlit_app.py`, `.env.example`, `README.md`, and `docs/design_note.md`. Removed legacy shims. |
| Stale provider text saying Groq / `llama-3.3-70b-versatile` in `app/main.py`, `app/streamlit_app.py`, `.env.example`, and `docs/design_note.md` | Updated active config/UI/docs to reflect the OpenAI-compatible provider (default Google Gemini `gemini-3.6-flash`). Preserved the historical Groq note for the prior `eval/live_eval_report.json` run in `docs/design_note.md`. |
| Duplicate static UI file `deskmind_ui.html` identical to `index.html` | Deleted `deskmind_ui.html` and removed its build/route entries from `vercel.json` and references from `README.md`. |
| Missing `pyproject.toml` and dev tool declarations; plain `pytest` failed with `ModuleNotFoundError: No module named 'app'` | Added `pyproject.toml` (ruff, pytest with `pythonpath = ["."]`, coverage, deptry) and `requirements-dev.txt`. |
| `deptry .` flagged `DEP002`: `pytest` in `requirements.txt` unused by `app/` | Moved `pytest` to `requirements-dev.txt`. |
| `ruff check .` reported 102 findings (77 `E501`, 13 `I001`, 6 `E402`, 3 `F401`, 2 `W292`, 1 `E741`) | Removed unused imports (`sys` in `app/main.py`, `os` in `app/streamlit_app.py`, `load_accounts` in `tests/test_evaluation.py`), removed unused `col1, col2 = st.columns([1, 1])` in `app/streamlit_app.py`, renamed `l` to `lvl` in `app/retrieval.py`, added `per-file-ignores` for `app/streamlit_app.py` `E402` (required by `sys.path.insert` for `streamlit run app/streamlit_app.py`), formatted with `ruff format .`, and wrapped remaining long lines. |

## 3. Baseline Measurements

### Test Suite & Coverage

Command (initial baseline on `main` before edits): `python -m pytest --cov=app --cov-report=term-missing`

- Result: **71 passed in 25.82s**
- Coverage: **782 Stmts, 257 Miss, 67%**

Command (after Phase 0 cleanup): `pytest --cov=app --cov-report=term-missing`

- Result: **71 passed in 10.54s**
- Coverage: **772 Stmts, 247 Miss, 68%**

| Module | Stmts | Miss | Cover |
| --- | ---: | ---: | ---: |
| `app/__init__.py` | 0 | 0 | 100% |
| `app/account_health.py` | 138 | 22 | 84% |
| `app/config.py` | 6 | 6 | 0% |
| `app/data.py` | 38 | 9 | 76% |
| `app/evaluation.py` | 228 | 22 | 90% |
| `app/main.py` | 53 | 53 | 0% |
| `app/retrieval.py` | 61 | 1 | 98% |
| `app/routing.py` | 11 | 0 | 100% |
| `app/schemas.py` | 52 | 0 | 100% |
| `app/streamlit_app.py` | 111 | 111 | 0% |
| `app/triage.py` | 74 | 23 | 69% |
| **TOTAL** | **772** | **247** | **68%** |

### Existing Live Evaluation Report (`eval/live_eval_report.json`)

- `evaluation_mode`: `live`
- `total_tests`: **12**
- `passed_tests`: **3** (`T2-01`, `T2-04`, `T2-06`)
- `failed_tests`: **9** (`T1-01`–`T1-06`, `T2-02`, `T2-03`, `T2-05`)
- `average_quality_score`: **0.784**
- `task1_average_quality_score`: **0.7278**
- `task2_average_quality_score`: **0.8403**

## 4. Final Check Outputs

```text
$ ruff format --check .
28 files already formatted
(exit 0)

$ ruff check .
All checks passed!
(exit 0)

$ vulture app tests --min-confidence 80
(no output, exit 0)

$ deptry .
Scanning 11 files...
Success! No dependency issues found.
(exit 0)

$ pytest --cov=app --cov-report=term-missing
71 passed in 10.54s
TOTAL 772 247 68%
(exit 0)
```

- **Stale reference scan** (`GROQ_|deskmind_ui` across tracked files excluding `.env`, `.git`, `__pycache__`): **0 matches**.
- **Secret scan** (regex for `gsk_`, `AIza...`, `sk-...`, `AKIA...` across tracked files excluding `.env`): **0 matches**. Note: `gitleaks` is not installed on this machine, so PowerShell `Select-String` was used.

## 5. Manual Note for Local Environment

- Local `.env` was **not** modified or printed. Rename `GROQ_API_KEY`, `GROQ_MODEL`, and `GROQ_BASE_URL` to `LLM_API_KEY`, `LLM_MODEL`, and `LLM_BASE_URL` in your local `.env` before running live LLM calls.
- CLI tools not installed on this machine: `docker`, `terraform`, `kind`, `gitleaks`.
