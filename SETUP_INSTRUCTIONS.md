# Alert Analyzer - Phase 1 Setup Instructions

## Step 1: Create Project Folder Structure

Open your terminal and run:

```bash
mkdir alert-analyzer
cd alert-analyzer
mkdir src
mkdir tests
mkdir templates
mkdir .github
mkdir .github/workflows
```

Or in VS Code:
1. Open VS Code
2. File → Open Folder → Create new folder called `alert-analyzer`
3. Create subfolders: `src`, `tests`, `templates`, `.github/workflows`

## Step 2: Create Virtual Environment

```bash
python -m venv venv
```

Activate it:
- **Windows:** `venv\Scripts\activate`
- **macOS/Linux:** `source venv/bin/activate`

You'll see `(venv)` in your terminal prompt.

## Step 3: Install Dependencies

Copy the contents of `requirements.txt` (below) into a file called `requirements.txt` in your project root.

Then run:
```bash
pip install -r requirements.txt
```

Wait for it to finish (~2 minutes).

## Step 4: Create All Python Files

You'll create 6 Python files. Copy each file's contents into VS Code and save with the exact filename in the `src/` folder.

**Files to create:**
1. `src/__init__.py`
2. `src/models.py`
3. `src/deduplicator.py`
4. `src/synthetic_data.py`
5. `src/main.py`
6. `.gitignore`

## Step 5: Generate Synthetic Data

```bash
python -m src.synthetic_data
```

This creates `alerts.json` in your project root with 100 fake alerts.

## Step 6: Run the Deduplicator

```bash
python -m src.main ingest alerts.json
python -m src.main deduplicate --threshold 0.7
```

You should see output like:
```
✅ Ingested 100 alerts
✅ Deduplicated to 5 unique incidents
```

**If it works → Phase 1 is complete!**

---

## Troubleshooting

**Error: "No module named src"**
- Make sure you're in the project root (where `venv/` is)
- Run: `python -m src.main` (not `python src/main.py`)

**Error: "ModuleNotFoundError: No module named 'pydantic'"**
- Run `pip install -r requirements.txt` again
- Make sure you activated the venv

**Error: "alerts.json not found"**
- Run `python -m src.synthetic_data` first
- Check that `alerts.json` exists in the root folder

---

## Next Steps

Once Phase 1 works:
1. Commit to Git: `git init`, `git add .`, `git commit -m "Phase 1: Alert deduplication"`
2. Wait for Phase 2 code from Claude
3. Repeat: Copy files → Test locally → Report bugs

**You now have a working alert deduplicator. Show this to recruiters.** 🚀
