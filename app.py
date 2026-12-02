import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, time
from pathlib import Path

DB_PATH = Path(__file__).with_name("events.db")

st.set_page_config(page_title="College Event Management", page_icon="🎓", layout="wide")

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, category TEXT, event_date TEXT, event_time TEXT,
        venue TEXT, organizer TEXT, capacity INTEGER, description TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS registrations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL, student_name TEXT NOT NULL,
        department TEXT, email TEXT, registered_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(event_id) REFERENCES events(id)
    )""")
    conn.commit()
    return conn

conn = get_conn()

st.markdown("""
<style>
  .main {background:#f6f8fc;}
  .block-container {padding-top:1.6rem; padding-bottom:2rem;}
  .hero {padding:26px 30px;border-radius:18px;background:linear-gradient(120deg,#102a56,#1769aa);color:white;margin-bottom:20px;}
  .hero h1 {font-size:2.1rem;margin:0 0 6px 0;}
  .hero p {margin:0;color:#e4efff;}
  div[data-testid="stMetric"] {background:white;padding:16px;border:1px solid #e8edf5;border-radius:14px;}
  .section-note {color:#667085;font-size:0.92rem;}
</style>
<div class="hero">
  <h1>🎓 College Event Management</h1>
  <p>Plan campus events, manage registrations, and keep every activity organized.</p>
</div>
""", unsafe_allow_html=True)

def load_events():
    return pd.read_sql_query("SELECT * FROM events ORDER BY event_date, event_time", conn)

def load_registrations():
    return pd.read_sql_query("""
        SELECT r.id, r.student_name, r.department, r.email, r.registered_at,
               e.title AS event_title, e.event_date
        FROM registrations r JOIN events e ON r.event_id=e.id
        ORDER BY r.registered_at DESC
    """, conn)

events = load_events()
registrations = load_registrations()

pages = ["Dashboard", "Create Event", "Manage Events", "Student Registration", "Registrations"]
page = st.sidebar.radio("Navigation", pages)
st.sidebar.markdown("---")
st.sidebar.caption("College Event Management System")
st.sidebar.caption("Streamlit + Python + SQLite")

if page == "Dashboard":
    st.subheader("Dashboard Overview")
    total_events = len(events)
    total_regs = len(registrations)
    upcoming = len(events[pd.to_datetime(events["event_date"], errors="coerce").dt.date >= date.today()]) if total_events else 0
    c1,c2,c3 = st.columns(3)
    c1.metric("Total Events", total_events)
    c2.metric("Upcoming Events", upcoming)
    c3.metric("Student Registrations", total_regs)
    st.markdown("### Upcoming & Recent Events")
    if events.empty:
        st.info("No events have been created yet. Use **Create Event** to add your first campus event.")
    else:
        display = events.copy()
        display["Registrations"] = display["id"].map(registrations.groupby("event_id").size() if not registrations.empty else {})
        st.dataframe(display[["title","category","event_date","event_time","venue","organizer","capacity","Registrations"]], use_container_width=True, hide_index=True)
    st.markdown("### Recent Registrations")
    if registrations.empty:
        st.info("Student registrations will appear here.")
    else:
        st.dataframe(registrations[["student_name","department","email","event_title","registered_at"]].head(8), use_container_width=True, hide_index=True)

elif page == "Create Event":
    st.subheader("Create a New Event")
    st.markdown('<p class="section-note">Enter the event details below to publish it in the event list.</p>', unsafe_allow_html=True)
    with st.form("create_event_form", clear_on_submit=True):
        title = st.text_input("Event title *", placeholder="e.g. National Level Technical Symposium")
        col1,col2 = st.columns(2)
        category = col1.selectbox("Category", ["Technical", "Cultural", "Sports", "Workshop", "Seminar", "Club Activity", "Other"])
        organizer = col2.text_input("Organizer / Department", placeholder="e.g. Department of CSE")
        col3,col4,col5 = st.columns(3)
        event_date = col3.date_input("Event date", min_value=date.today())
        event_time = col4.time_input("Event time", value=time(9,0))
        venue = col5.text_input("Venue", placeholder="e.g. Main Auditorium")
        capacity = st.number_input("Registration capacity", min_value=1, max_value=10000, value=100)
        description = st.text_area("Description", placeholder="Briefly describe the event, eligibility, and instructions.")
        submitted = st.form_submit_button("Publish Event", type="primary", use_container_width=True)
        if submitted:
            if not title.strip():
                st.error("Please enter an event title.")
            else:
                conn.execute("""INSERT INTO events
                    (title,category,event_date,event_time,venue,organizer,capacity,description)
                    VALUES (?,?,?,?,?,?,?,?)""",
                    (title.strip(), category, str(event_date), event_time.strftime("%H:%M"),
                     venue.strip(), organizer.strip(), int(capacity), description.strip()))
                conn.commit()
                st.success("Event created successfully!")
                st.rerun()

elif page == "Manage Events":
    st.subheader("Manage Events")
    if events.empty:
        st.info("There are no events to manage.")
    else:
        for _, ev in events.iterrows():
            with st.expander(f"{ev['title']}  ·  {ev['event_date']}  ·  {ev['category']}"):
                st.write(ev["description"] or "No description provided.")
                st.write(f"**Venue:** {ev['venue'] or 'Not specified'}  |  **Organizer:** {ev['organizer'] or 'Not specified'}")
                count = int((registrations["event_title"] == ev["title"]).sum()) if not registrations.empty else 0
                st.write(f"**Registrations:** {count} / {ev['capacity']}")
                if st.button("Delete event", key=f"delete_{ev['id']}", type="secondary"):
                    conn.execute("DELETE FROM registrations WHERE event_id=?", (int(ev["id"]),))
                    conn.execute("DELETE FROM events WHERE id=?", (int(ev["id"]),))
                    conn.commit()
                    st.success("Event deleted.")
                    st.rerun()

elif page == "Student Registration":
    st.subheader("Student Event Registration")
    if events.empty:
        st.info("No events are currently available for registration.")
    else:
        event_options = {f"{r['title']} — {r['event_date']} ({r['venue'] or 'Venue TBA'})": int(r["id"]) for _,r in events.iterrows()}
        selected = st.selectbox("Choose an event", list(event_options.keys()))
        event_id = event_options[selected]
        ev = events[events["id"] == event_id].iloc[0]
        current_count = int((registrations["event_title"] == ev["title"]).sum()) if not registrations.empty else 0
        st.caption(f"Available seats: {max(0, int(ev['capacity']) - current_count)}")
        with st.form("student_registration_form", clear_on_submit=True):
            student_name = st.text_input("Student name *")
            department = st.text_input("Department / Year", placeholder="e.g. CSE - III Year")
            email = st.text_input("Email address *")
            register = st.form_submit_button("Register for Event", type="primary", use_container_width=True)
            if register:
                if not student_name.strip() or not email.strip():
                    st.error("Name and email are required.")
                elif current_count >= int(ev["capacity"]):
                    st.error("Sorry, this event has reached its registration capacity.")
                else:
                    duplicate = conn.execute("SELECT 1 FROM registrations WHERE event_id=? AND lower(email)=lower(?)", (event_id,email.strip())).fetchone()
                    if duplicate:
                        st.warning("This email is already registered for the selected event.")
                    else:
                        conn.execute("INSERT INTO registrations (event_id,student_name,department,email) VALUES (?,?,?,?)",
                                     (event_id,student_name.strip(),department.strip(),email.strip()))
                        conn.commit()
                        st.success("Registration completed successfully!")

elif page == "Registrations":
    st.subheader("Registration Records")
    if registrations.empty:
        st.info("No students have registered yet.")
    else:
        search = st.text_input("Search by student, department, email, or event")
        filtered = registrations.copy()
        if search.strip():
            mask = filtered.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False))
            filtered = filtered[mask.any(axis=1)]
        st.dataframe(filtered[["student_name","department","email","event_title","event_date","registered_at"]], use_container_width=True, hide_index=True)
        csv = filtered.to_csv(index=False).encode("utf-8")
        st.download_button("Download registrations as CSV", csv, "event_registrations.csv", "text/csv")
