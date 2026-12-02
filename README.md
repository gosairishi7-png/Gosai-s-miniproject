# College Event Management

A Streamlit-based college event management application built with Python, HTML/CSS styling, and SQLite.

## Features
- Dashboard with event and registration statistics
- Create and publish college events
- View and delete events
- Student event registration with duplicate-email and capacity checks
- Search registration records
- Export registrations to CSV
- SQLite database created automatically

## Deploy on Streamlit Community Cloud
1. Extract this ZIP file.
2. Upload the project files to a GitHub repository.
3. Open https://share.streamlit.io/ and sign in with GitHub.
4. Select **New app** and choose your repository and branch.
5. Set **Main file path** to `app.py`.
6. Click **Deploy**.

## Run locally
```bash
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

The `events.db` database is created automatically when the app starts. On Streamlit Community Cloud, local SQLite storage may reset when the app environment is rebuilt.
