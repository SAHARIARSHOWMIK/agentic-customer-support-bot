AGENTIC CUSTOMER SUPPORT BOT — WINDOWS QUICK START
==================================================

Requirements
------------
1. Python 3.12
2. Node.js 22 or newer
3. Internet access during first dependency installation

First-time setup
----------------
Double-click:

    setup_windows.bat

This creates .venv, installs Python dependencies, creates .env from
.env.example, and installs the React frontend dependencies.

Run the platform
----------------
1. Double-click start_backend.bat
2. Double-click seed_demo.bat once to load showcase data
3. Double-click start_frontend.bat in a second window
4. Open http://localhost:5173

API documentation
-----------------
http://localhost:8000/docs

Health endpoint
---------------
http://localhost:8000/health

Tests
-----
Double-click:

    run_tests.bat

Docker
------
Run:

    docker compose up --build

Then open http://localhost:8080
