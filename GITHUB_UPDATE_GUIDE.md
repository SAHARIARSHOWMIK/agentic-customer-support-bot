# Update the Existing GitHub Repository

This package upgrades the existing repository:

`https://github.com/SAHARIARSHOWMIK/agentic-customer-support-bot`

Do not create a second repository.

## 1. Extract this package

Extract the ZIP so the upgraded source folder is:

```text
C:\Users\showmik\Downloads\agentic-customer-support-bot-upgraded-final
```

## 2. Clone the current repository

```powershell
cd "C:\Users\showmik\Downloads"
git clone https://github.com/SAHARIARSHOWMIK/agentic-customer-support-bot.git agentic-customer-support-bot-repo-update
```

## 3. Mirror the upgraded files into the clone

```powershell
$source = "C:\Users\showmik\Downloads\agentic-customer-support-bot-upgraded-final"
$target = "C:\Users\showmik\Downloads\agentic-customer-support-bot-repo-update"

robocopy $source $target /MIR /XD ".git" ".venv" "node_modules" "dist" "__pycache__" ".pytest_cache" /XF ".env" "app.db" "*.sqlite" "*.sqlite3"
```

Robocopy result codes from 0 through 7 normally indicate a successful copy.
The old `dashboard/` directory and `start_dashboard.bat` will be removed because
version 2 uses the React `frontend/` application.

## 4. Review and test

```powershell
cd "C:\Users\showmik\Downloads\agentic-customer-support-bot-repo-update"
git status
setup_windows.bat
run_tests.bat
```

## 5. Commit everything together

```powershell
git add -A
git commit -m "Upgrade customer support platform and React operations console"
git push origin main
```

## 6. Verify GitHub

Check the repository home page and the newest Actions run. Confirm that:

- README screenshots render;
- `frontend/` is present;
- the old Streamlit `dashboard/` directory is removed;
- backend tests, frontend type checks/build, and container builds pass;
- `.env`, `app.db`, `.venv`, `node_modules`, and `dist` are absent.
