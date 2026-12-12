import base64
import os
import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

st.set_page_config(page_title="CityCare Hospital", page_icon="🏥", layout="wide")

PHONE = "+91 00000 00000"  # type your contact number here

# Background: uses bg.jpg from your folder if it is there
photo = ""
if os.path.exists("bg.jpg"):
    with open("bg.jpg", "rb") as f:
        photo = f", url(data:image/jpeg;base64,{base64.b64encode(f.read()).decode()})"

st.markdown(f"""<style>
.stApp {{background:#f2f8f9; color:#12343b;}}
.stApp label, .stApp p, h1, h2, h3 {{color:#12343b;}}
.hero {{background:linear-gradient(100deg,rgba(3,45,60,.95),rgba(8,120,130,.45)){photo};
  background-size:cover; background-position:center; border-radius:22px; padding:80px 40px;}}
.hero h1 {{color:white; font-size:3.2rem;}} .hero p {{color:#d9f7f4; font-size:1.2rem;}}
.card {{background:white; border-radius:20px; padding:32px 18px; text-align:center;
  box-shadow:0 8px 24px rgba(5,80,90,.12); margin:12px 0; min-height:230px;}}
.card div {{font-size:3.5rem;}} .card h3 {{color:#087882;}}
.foot {{background:#042f38; border-radius:20px; padding:32px; text-align:center; margin-top:40px;}}
.stApp .foot p {{color:#9ff0e4;}}
.stButton button, .stFormSubmitButton button {{background:#087882; border:none; border-radius:10px;}}
.stButton button p, .stFormSubmitButton button p {{color:white;}}
input, [data-baseweb="select"] * {{background:white !important; color:#12343b !important;}}
.stApp button {{background:#087882 !important; border:none !important;}}
.stApp button, .stApp button * {{color:white !important;}}
[data-testid="stAlert"] * {{color:#12343b !important;}}
</style>""", unsafe_allow_html=True)

con = sqlite3.connect("hms.db")
con.execute("PRAGMA foreign_keys = ON")
con.executescript("""
CREATE TABLE IF NOT EXISTS patients(id INTEGER PRIMARY KEY, name TEXT, age INTEGER,
  gender TEXT, phone TEXT, disease TEXT);
CREATE TABLE IF NOT EXISTS doctors(id INTEGER PRIMARY KEY, name TEXT, speciality TEXT, fee REAL);
CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY,
  patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,
  doctor_id INTEGER REFERENCES doctors(id),
  day TEXT, slot TEXT, UNIQUE(doctor_id, day, slot));
CREATE TABLE IF NOT EXISTS beds(bed TEXT PRIMARY KEY,
  patient_id INTEGER UNIQUE REFERENCES patients(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS queue(patient_id INTEGER PRIMARY KEY
  REFERENCES patients(id) ON DELETE CASCADE, level INTEGER, arrived TEXT DEFAULT CURRENT_TIMESTAMP);
""")


def table(query, params=()):
    return pd.read_sql_query(query, con, params=params)


def run(query, params=()):
    with con:
        con.execute(query, params)


def show(data):
    st.dataframe(data, hide_index=True, use_container_width=True)


def go(name):
    st.session_state.page = name


st.markdown("## 🏥 CityCare Hospital")
page = st.radio("Menu", ["Home", "Find Doctor", "Patients", "Appointments", "Beds", "Emergency", "Dashboard", "Contact"],
                key="page", horizontal=True, label_visibility="collapsed")

# Staff pages need a login (demo only)
if page in ["Patients", "Appointments", "Beds", "Emergency", "Dashboard"] and not st.session_state.get("staff"):
    st.subheader("Staff login")
    with st.form("login"):
        user = st.text_input("Username").strip()
        password = st.text_input("Password", type="password").strip()
        submitted = st.form_submit_button("Log in")
    if submitted:
        if user.lower() == "admin" and password == "admin123":
            st.session_state.staff = True
            st.rerun()
        st.error("Incorrect username or password")
    st.stop()

if page == "Home":
    st.markdown("""<div class="hero"><p>Smart hospital management</p>
    <h1>Better Care.<br>Faster Service.</h1>
    <p>Patients, doctors, appointments and bills in one simple place.</p></div>""",
                unsafe_allow_html=True)
    a, b = st.columns(2)
    a.button("Find a doctor", on_click=go, args=("Find Doctor",), use_container_width=True)
    b.button("Book an appointment", on_click=go, args=("Appointments",), use_container_width=True)
    st.markdown("### Our services")
    services = [("🧑‍⚕️", "Expert Doctors", "Search doctors by speciality."),
                ("📅", "Appointments", "Book a time without double-booking."),
                ("🧾", "Billing", "Download the consultation bill.")]
    targets = ["Find Doctor", "Appointments", "Appointments"]
    for col, (icon, title, text), target in zip(st.columns(3), services, targets):
        col.markdown(f'<div class="card"><div>{icon}</div><h3>{title}</h3><p>{text}</p></div>',
                     unsafe_allow_html=True)
        col.button(f"Open {title}", on_click=go, args=(target,), use_container_width=True)

elif page == "Find Doctor":
    word = st.text_input("Search by name or speciality", placeholder="Cardiology").strip()
    recent = st.session_state.setdefault("recent", [])
    if word and word not in recent:
        recent.append(word)
    show(table("SELECT name, speciality, fee FROM doctors WHERE name LIKE ? OR speciality LIKE ?",
               (f"%{word}%", f"%{word}%")))
    if recent:
        st.write("Recent searches: " + ", ".join(recent[-5:]))
        st.button("Clear history", on_click=recent.clear)
    if st.session_state.get("staff"):
        with st.form("add_doctor", clear_on_submit=True):
            name = st.text_input("New doctor's name")
            spec = st.selectbox("Speciality", ["General", "Cardiology", "Orthopaedics", "Paediatrics"])
            fee = st.number_input("Fee (₹)", 0, 10000, 500)
            if st.form_submit_button("Add doctor") and name.strip():
                run("INSERT INTO doctors(name,speciality,fee) VALUES(?,?,?)", (name.strip(), spec, fee))
                st.rerun()

elif page == "Patients":
    with st.form("add_patient", clear_on_submit=True):
        name = st.text_input("Name")
        age = st.number_input("Age", 0, 120, 25)
        gender = st.selectbox("Gender", ["Female", "Male", "Other"])
        phone = st.text_input("Phone (10 digits)")
        disease = st.text_input("Disease")
        if st.form_submit_button("Add patient"):
            if name.strip() and disease.strip() and phone.isdigit() and len(phone) == 10:
                run("INSERT INTO patients(name,age,gender,phone,disease) VALUES(?,?,?,?,?)",
                    (name.strip(), age, gender, phone, disease.strip().title()))
                st.success("Patient added")
            else:
                st.error("Enter a name, a disease and a 10-digit phone number")
    search = st.text_input("Search patient by name")
    data = table("SELECT * FROM patients WHERE name LIKE ?", (f"%{search}%",))
    show(data)
    st.download_button("Download as CSV", data.to_csv(index=False), "patients.csv")
    if not data.empty:
        pid = st.selectbox("Patient ID to delete", data.id)
        sure = st.checkbox("Yes, delete this patient and their appointments")
        if st.button("Delete patient", disabled=not sure):
            run("DELETE FROM patients WHERE id=?", (int(pid),))
            st.rerun()

elif page == "Appointments":
    patients = table("SELECT id, name FROM patients")
    doctors = table("SELECT id, name FROM doctors")
    if patients.empty or doctors.empty:
        st.info("Add a patient (Patients page) and a doctor (Find Doctor page) first.")
        st.stop()
    pnames = dict(zip(patients.id.tolist(), patients.name))
    dnames = dict(zip(doctors.id.tolist(), doctors.name))
    pid = st.selectbox("Patient", list(pnames), format_func=pnames.get)
    did = st.selectbox("Doctor", list(dnames), format_func=dnames.get)
    day = st.date_input("Date", min_value=date.today())
    slot = st.selectbox("Time", ["10:00", "11:00", "12:00", "16:00", "17:00"])
    if st.button("Book appointment"):
        try:
            run("INSERT INTO appointments(patient_id,doctor_id,day,slot) VALUES(?,?,?,?)",
                (pid, did, str(day), slot))
            st.success("Appointment booked")
        except sqlite3.IntegrityError:
            st.error("This doctor is already booked then. Choose another time.")
    data = table("""SELECT a.id, p.name patient, d.name doctor, a.day, a.slot, d.fee
                    FROM appointments a JOIN patients p ON p.id=a.patient_id
                    JOIN doctors d ON d.id=a.doctor_id ORDER BY a.day, a.slot""")
    show(data)
    if not data.empty:
        aid = st.selectbox("Appointment ID for bill", data.id)
        r = data[data.id == aid].iloc[0]
        bill = (f"CITYCARE HOSPITAL\nBill no: {aid}\nPatient: {r.patient}\nDoctor: {r.doctor}\n"
                f"Date: {r.day} {r.slot}\nConsultation fee: Rs. {r.fee:.2f}\n")
        st.download_button("Download bill", bill, f"bill_{aid}.txt")

elif page == "Beds":
    used = table("SELECT b.bed, b.patient_id, p.name FROM beds b JOIN patients p ON p.id=b.patient_id")
    taken = dict(zip(used.bed, used.name))
    free = []
    for ward, code in [("General Ward", "G"), ("ICU", "I"), ("Private Rooms", "P")]:
        st.subheader(ward)
        for n, col in enumerate(st.columns(5), 1):
            bed = f"{code}{n}"
            if bed in taken:
                col.error(f"{bed}: {taken[bed]}")
            else:
                col.success(f"{bed}: Free")
                free.append(bed)
    waiting = table("SELECT id, name FROM patients WHERE id NOT IN (SELECT patient_id FROM beds)")
    names = dict(zip(waiting.id.tolist(), waiting.name))
    if free and names:
        pid = st.selectbox("Patient to admit", list(names), format_func=names.get)
        bed = st.selectbox("Free bed", free)
        if st.button("Admit patient"):
            run("INSERT INTO beds VALUES(?,?)", (bed, pid))
            st.rerun()
    if taken:
        bed = st.selectbox("Bed to discharge", list(taken))
        if st.button("Discharge patient"):
            run("DELETE FROM beds WHERE bed=?", (bed,))
            st.rerun()

elif page == "Emergency":
    levels = {1: "Critical", 2: "Urgent", 3: "Normal"}
    patients = table("SELECT id, name FROM patients WHERE id NOT IN (SELECT patient_id FROM queue)")
    names = dict(zip(patients.id.tolist(), patients.name))
    if names:
        pid = st.selectbox("Patient", list(names), format_func=names.get)
        level = st.selectbox("Priority (decided by medical staff)", list(levels), format_func=levels.get)
        if st.button("Add to queue"):
            run("INSERT INTO queue(patient_id, level) VALUES(?,?)", (pid, level))
            st.rerun()
    line = table("SELECT q.patient_id, p.name, q.level FROM queue q "
                 "JOIN patients p ON p.id=q.patient_id ORDER BY q.level, q.arrived")
    if line.empty:
        st.info("No one is waiting.")
    else:
        line["priority"] = line.level.map(levels)
        st.subheader(f"Next: {line.name[0]} ({line.priority[0]})")
        show(line[["name", "priority"]])
        if st.button("Call next patient"):
            run("DELETE FROM queue WHERE patient_id=?", (int(line.patient_id[0]),))
            st.rerun()

elif page == "Dashboard":
    for col, name in zip(st.columns(3), ["patients", "doctors", "appointments"]):
        col.metric(name.title(), int(table(f"SELECT COUNT(*) n FROM {name}").n[0]))
    data = table("SELECT disease, COUNT(*) total FROM patients GROUP BY disease")
    if not data.empty:
        st.bar_chart(data, x="disease", y="total")

else:
    st.markdown('<div class="card"><div>📞</div><h3>Contact us</h3>'
                f'<p>Phone: {PHONE}</p><p>This is a college project.</p></div>',
                unsafe_allow_html=True)

st.markdown(f'<div class="foot"><p>🏥 CityCare Hospital</p><p>📞 {PHONE}</p><p>© 2026 College Project</p></div>',
            unsafe_allow_html=True)
