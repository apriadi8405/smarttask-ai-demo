"""SmartTask AI: demo tugas besar Agentic AI, Python + Streamlit + Gemini."""
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
import os
from dotenv import load_dotenv
import streamlit as st
from streamlit_calendar import calendar

from scheduler import generate_proposal, proposal_is_safe
from storage import (init, tasks, events, add_task, set_done, delete_task,
                     add_event, delete_event, save_proposal)
from calendar_io import parse_ics, export_ics

load_dotenv()
init()
st.set_page_config(page_title="SmartTask AI", page_icon="📚", layout="wide")
NOW = datetime.now(ZoneInfo("Asia/Jakarta")).replace(tzinfo=None)

st.title("📚 SmartTask AI")
st.caption("Agent pengatur tugas otomatis berdasarkan kalender • Demo lokal • Zona waktu WIB")

with st.sidebar:
    st.header("⚙️ Pengaturan")
    api_key = st.text_input("Gemini API Key", value=os.getenv("GEMINI_API_KEY", ""),
                            type="password", help="Jangan bagikan API Key ke orang lain.")
    days = st.selectbox("Jadwal untuk berapa hari?", [7, 14], index=0)
    start_hour = st.slider("Mulai belajar (WIB)", 6, 18, 8)
    end_hour = st.slider("Selesai belajar (WIB)", 19, 24, 22)
    daily_limit = st.slider("Maksimal belajar per hari (jam)", 1, 8, 3)
    st.info("Agenda kalender digunakan sebagai waktu sibuk. AI hanya mengusulkan, tidak otomatis menyimpan jadwal.")
    if st.button("Isi data contoh untuk demo"):
        if tasks() or events():
            st.warning("Data sudah ada. Tombol demo hanya untuk database kosong.")
        else:
            for title, course, delta, duration, importance in [
                ("Laporan Praktikum", "Praktikum", 2, 120, 5),
                ("Tugas Pancasila", "Pancasila", 4, 60, 3),
                ("Persiapan Presentasi", "K3", 6, 120, 4),
            ]:
                due = datetime.combine(NOW.date()+timedelta(days=delta), time(22, 0))
                add_task(title, course, due.isoformat(timespec="minutes"), duration, importance)
            for day_delta, h in [(1, 9), (1, 13), (2, 10)]:
                s = datetime.combine(NOW.date()+timedelta(days=day_delta), time(h, 0))
                add_event("Kuliah / kegiatan", s.isoformat(timespec="minutes"),
                          (s+timedelta(hours=2)).isoformat(timespec="minutes"))
            st.session_state["proposal"] = None
            st.success("Contoh tugas dan kegiatan berhasil dimasukkan.")
            st.rerun()

all_tasks = tasks()
all_events = events()
pending_count = sum(not t["done"] for t in all_tasks)
cols = st.columns(3)
cols[0].metric("Tugas belum selesai", pending_count)
cols[1].metric("Agenda kalender", len(all_events))
cols[2].metric("Sesi belajar tersimpan", sum(e["kind"] == "planned" for e in all_events))

tab_tasks, tab_cal, tab_ai, tab_info = st.tabs(["📝 Tugas", "📅 Kalender", "🤖 Susun Jadwal AI", "📖 Panduan"])

with tab_tasks:
    st.subheader("Tambah tugas")
    with st.form("new_task", clear_on_submit=True):
        a, b = st.columns(2)
        name = a.text_input("Nama tugas", placeholder="Laporan praktikum")
        course = b.text_input("Mata kuliah", placeholder="Praktikum")
        c, d, e = st.columns(3)
        due_date = c.date_input("Tanggal deadline", NOW.date()+timedelta(days=2))
        due_time = d.time_input("Jam deadline", time(22, 0))
        minutes = e.number_input("Estimasi waktu (menit)", min_value=30, max_value=1200, value=120, step=30)
        importance = st.slider("Tingkat kepentingan", 1, 5, 3)
        submitted = st.form_submit_button("Simpan tugas", type="primary")
    if submitted:
        due = datetime.combine(due_date, due_time)
        if not name.strip() or not course.strip():
            st.error("Nama tugas dan mata kuliah harus diisi.")
        elif due <= NOW:
            st.error("Deadline harus di masa depan.")
        else:
            add_task(name.strip(), course.strip(), due.isoformat(timespec="minutes"), int(minutes), importance)
            st.session_state["proposal"] = None
            st.success("Tugas disimpan.")
            st.rerun()
    st.subheader("Daftar tugas")
    if not all_tasks:
        st.info("Belum ada tugas. Tambahkan tugas atau gunakan data contoh.")
    for t in all_tasks:
        with st.container(border=True):
            a, b, c = st.columns([6, 2, 2])
            a.markdown(f"**{t['name']}** — {t['course']}")
            a.caption(f"Deadline: {t['deadline'].replace('T', ' ')} WIB | {t['minutes']} menit | Kepentingan {t['importance']}/5")
            if b.button("↩️ Aktifkan" if t["done"] else "✅ Selesai", key=f"done-{t['id']}"):
                set_done(t["id"], not bool(t["done"]))
                st.session_state["proposal"] = None
                st.rerun()
            if c.button("🗑️ Hapus", key=f"delete-{t['id']}"):
                delete_task(t["id"])
                st.session_state["proposal"] = None
                st.rerun()

with tab_cal:
    st.subheader("Masukkan kegiatan yang sudah ada")
    st.caption("Contoh: jadwal kuliah, rapat organisasi, kerja, atau acara keluarga. Waktu ini dianggap sibuk.")
    with st.form("busy_form", clear_on_submit=True):
        ev_title = st.text_input("Nama kegiatan", placeholder="Kuliah Robotika")
        x, y, z = st.columns(3)
        ev_day = x.date_input("Tanggal kegiatan", NOW.date())
        ev_start = y.time_input("Mulai", time(9, 0))
        ev_end = z.time_input("Selesai", time(11, 0))
        ev_submit = st.form_submit_button("Tambahkan ke kalender", type="primary")
    if ev_submit:
        start = datetime.combine(ev_day, ev_start)
        end = datetime.combine(ev_day, ev_end)
        if not ev_title.strip() or end <= start:
            st.error("Isi nama kegiatan dan pastikan jam selesai setelah jam mulai.")
        else:
            add_event(ev_title.strip(), start.isoformat(timespec="minutes"), end.isoformat(timespec="minutes"))
            st.session_state["proposal"] = None
            st.rerun()

    with st.expander("Impor agenda dari Google Calendar (.ics)"):
        st.caption("Ini impor snapshot, bukan sinkronisasi otomatis. Ekspor kalender dari Google Calendar, ekstrak ZIP jika diperlukan, lalu unggah satu file .ics.")
        uploaded = st.file_uploader("Pilih file .ics", type=["ics"])
        if st.button("Impor agenda"):
            if uploaded is None:
                st.warning("Pilih file .ics terlebih dahulu.")
            elif uploaded.size > 5_000_000:
                st.error("File terlalu besar (maksimum 5 MB).")
            else:
                try:
                    imported = parse_ics(uploaded.getvalue(), NOW, days=30)
                    for e in imported:
                        add_event(e["title"], e["start"], e["end"], external_uid=e["external_uid"])
                    st.session_state["proposal"] = None
                    st.success(f"{len(imported)} kemunculan agenda diproses (duplikat diabaikan).")
                    st.rerun()
                except Exception as exc:
                    st.error(f"File kalender tidak bisa dibaca: {exc}")

    calendar_events = []
    for e in all_events:
        color = "#64748b" if e["kind"] == "busy" else "#15803d"
        calendar_events.append({"title": e["title"], "start": e["start"], "end": e["end"],
                                "backgroundColor": color, "borderColor": color})
    proposal = st.session_state.get("proposal")
    if proposal:
        for e in proposal["sessions"]:
            calendar_events.append({"title": "USUL: " + e["title"], "start": e["start"], "end": e["end"],
                                    "backgroundColor": "#d97706", "borderColor": "#d97706"})
    calendar(events=calendar_events,
             options={"initialView": "timeGridWeek", "initialDate": NOW.date().isoformat(),
                      "locale": "id", "firstDay": 1, "nowIndicator": True,
                      "height": 650, "slotMinTime": "06:00:00", "slotMaxTime": "24:00:00",
                      "headerToolbar": {"left":"prev,next today", "center":"title", "right":"dayGridMonth,timeGridWeek,timeGridDay"}},
             key="smarttask-calendar")
    st.caption("Abu-abu = agenda sibuk • Hijau = jadwal disimpan • Oranye = usulan AI belum disetujui")
    if all_events:
        st.subheader("Kelola agenda tersimpan")
        label_to_id = {f"{e['title']} | {e['start'].replace('T', ' ')} | {e['id'][:6]}":e["id"] for e in all_events}
        choice = st.selectbox("Pilih agenda yang ingin dihapus", list(label_to_id))
        if st.button("Hapus agenda terpilih"):
            delete_event(label_to_id[choice])
            st.session_state["proposal"] = None
            st.rerun()
        study_only = [e for e in all_events if e["kind"] == "planned"]
        if study_only:
            st.download_button("⬇️ Unduh jadwal belajar (.ics)", data=export_ics(study_only),
                               file_name="smarttask_jadwal.ics", mime="text/calendar")

with tab_ai:
    st.subheader("Buat jadwal berdasarkan kalender")
    st.write("Sistem akan melihat kegiatan yang sudah ada, menghitung waktu kosong, lalu mengusulkan jadwal tanpa bentrok.")
    instructions = st.text_area("Instruksi tambahan (opsional)",
                                placeholder="Contoh: Saya mau dahulukan tugas Pancasila karena besok ada diskusi kelompok.")
    a, b = st.columns(2)
    run_ai = a.button("🤖 Minta Gemini susun jadwal", type="primary", use_container_width=True)
    run_offline = b.button("🧮 Coba penjadwal tanpa AI", use_container_width=True)
    if run_ai or run_offline:
        if not any(not t["done"] for t in all_tasks):
            st.error("Masukkan minimal satu tugas yang belum selesai.")
        elif end_hour <= start_hour:
            st.error("Jam selesai harus setelah jam mulai.")
        elif run_ai and not api_key.strip():
            st.error("Masukkan Gemini API Key di sidebar. Tanpa API Key, gunakan mode tanpa AI untuk uji penjadwal.")
        else:
            try:
                if run_ai:
                    from agent import propose_with_gemini
                    with st.spinner("Gemini membaca tugas, kalender, dan memanggil tools..."):
                        result, explanation, log = propose_with_gemini(
                            api_key.strip(), all_tasks, all_events, NOW, days,
                            start_hour, end_hour, daily_limit, instructions)
                    st.session_state["mode"] = "AI Agent aktif (Gemini)"
                    st.session_state["ai_explanation"] = explanation
                    st.session_state["tool_log"] = log
                else:
                    result = generate_proposal(all_tasks, all_events, NOW, days,
                                               start_hour, end_hour, daily_limit)
                    st.session_state["mode"] = "Simulasi algoritma saja — bukan Agentic AI"
                    st.session_state["ai_explanation"] = "Jadwal dibuat oleh Python tanpa panggilan LLM."
                    st.session_state["tool_log"] = []
                st.session_state["proposal"] = result
            except Exception as exc:
                st.error(f"Gagal menyusun jadwal: {exc}")
    proposal = st.session_state.get("proposal")
    if proposal:
        st.success(st.session_state.get("mode", "Rencana selesai"))
        st.write(st.session_state.get("ai_explanation", ""))
        if st.session_state.get("tool_log"):
            st.caption("Jejak tool: " + " → ".join(st.session_state["tool_log"]))
        st.info(proposal["message"])
        if proposal["sessions"]:
            st.dataframe([{"Tugas": s["title"], "Mulai": s["start"].replace("T", " "),
                           "Selesai": s["end"].replace("T", " ")} for s in proposal["sessions"]],
                         hide_index=True, use_container_width=True)
        else:
            st.warning("Belum ada slot jadwal yang dapat diisi dalam rentang ini.")
        if proposal["unscheduled"]:
            st.warning("Tugas belum terjadwalkan penuh: " + "; ".join(
                f"{t['task']} (sisa {t['remaining_minutes']} menit)" for t in proposal["unscheduled"]))
        a, b = st.columns(2)
        if a.button("✅ Setujui dan simpan", disabled=not bool(proposal["sessions"]), type="primary"):
            if not proposal_is_safe(proposal, events()):
                st.error("Ada jadwal baru yang bentrok. Silakan susun ulang.")
            else:
                save_proposal(proposal)
                st.session_state["proposal"] = None
                st.success("Jadwal telah disimpan! Buka tab Kalender.")
                st.rerun()
        if b.button("❌ Batalkan usulan"):
            st.session_state["proposal"] = None
            st.rerun()

with tab_info:
    st.markdown("""
    ### Cara demo
    1. Klik **Isi data contoh** di sidebar, atau masukkan tugas di tab Tugas.
    2. Tambahkan kegiatan kuliah di tab Kalender atau impor file `.ics`.
    3. Masukkan API Key Gemini di sidebar untuk mode **Agentic AI**.
    4. Klik **Minta Gemini susun jadwal**. Lihat jejak fungsi yang dipanggil.
    5. Cek hasil di tab Kalender (warna oranye). Klik **Setujui dan simpan**.
    6. Jadwal akan berubah menjadi hijau; unduh `.ics` jika ingin memasukkannya ke Google Calendar.

    **Catatan:** Mode tanpa AI hanya menguji algoritma penjadwal, bukan model Agentic AI.
    Kalender dari Google diimpor manual melalui `.ics`, bukan terhubung real-time.
    Rencana tidak langsung disimpan oleh model; pengguna harus menyetujuinya.
    """)
