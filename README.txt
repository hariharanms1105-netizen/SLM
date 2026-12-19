HARIHARAN PERSONAL AI - MODERN LOCALHOST VERSION

1. Extract this ZIP file.
2. Open the extracted folder in VS Code.
3. Open Terminal in VS Code.
4. Run:
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   python -m streamlit run app.py
5. Open http://localhost:8501 in your browser.

Keep all project files in the same folder. The app reads
hariharan_personal_data.json and uses local TF-IDF question matching.
The included .pth model is preserved in the project but is not used by
this Streamlit version yet.

Privacy: This folder contains personal information. Do not publish it
in a public GitHub repository.
