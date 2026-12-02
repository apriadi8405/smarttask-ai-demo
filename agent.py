"""Satu LLM Gemini; tools tetap dijalankan oleh Python lokal."""
from google import genai
from google.genai import types
from scheduler import generate_proposal

MODEL = "gemini-3.8-flash"


def propose_with_gemini(api_key, tasks, events, now, days, start_hour,
                        end_hour, daily_limit_hours, instructions):
    log = []
    latest = {"proposal": None}

    def cek_tugas() -> dict:
        """Melihat daftar tugas mahasiswa dan tenggat waktu masing-masing."""
        log.append("cek_tugas")
        return {"tasks": [dict(id=t["id"], name=t["name"],
                               course=t["course"], deadline=t["deadline"],
                               minutes=t["minutes"], importance=t["importance"],
                               done=bool(t["done"])) for t in tasks]}

    def cek_kalender() -> dict:
        """Melihat acara yang sudah terisi pada kalender dan jam kosong."""
        log.append("cek_kalender")
        return {"busy_events": [{"title": e["title"], "start": e["start"],
                                 "end": e["end"]} for e in events],
                "study_hours": [start_hour, end_hour],
                "daily_study_limit_hours": daily_limit_hours,
                "now_local": now.isoformat(timespec="minutes")}

    def susun_jadwal(prioritas_tambahan: str = "") -> dict:
        """Menyusun jadwal bebas bentrok dari data tugas dan kalender.

        Args:
            prioritas_tambahan: Nama tugas/mata kuliah yang harus diprioritaskan
                jika pengguna meminta secara eksplisit; kosong jika tidak.
        """
        log.append(f"susun_jadwal({prioritas_tambahan})")
        p = generate_proposal(tasks, events, now=now, days=days,
                              start_hour=start_hour, end_hour=end_hour,
                              daily_limit_hours=daily_limit_hours,
                              preferred_task_name=prioritas_tambahan)
        latest["proposal"] = p
        return p

    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=("Bantu pengguna menyusun jadwal tugas berdasarkan agenda kalender. "
                      "PANGGIL tools cek_tugas, cek_kalender, dan susun_jadwal, sesuai urutan. "
                      "Jangan menebak jam kosong. "
                      "Jika pengguna secara jelas menyebut tugas yang didahulukan, isikan "
                      "prioritas_tambahan ke susun_jadwal. "
                      f"Instruksi tambahan pengguna: {instructions or 'Tidak ada.'}"),
            config=types.GenerateContentConfig(
                system_instruction=("Kamu asisten perencanaan tugas mahasiswa. "
                                    "Tools hanya untuk membaca data dan mengusulkan jadwal, "
                                    "bukan menyimpan tanpa persetujuan. "
                                    "Gunakan hasil hitung Python. Bahasa Indonesia ringkas."),
                tools=[cek_tugas, cek_kalender, susun_jadwal],
                automatic_function_calling=types.AutomaticFunctionCallingConfig(maximum_remote_calls=8),
                temperature=0.1,
            ),
        )
    finally:
        client.close()
    if latest["proposal"] is None:
        raise RuntimeError("Model belum menjalankan tool susun_jadwal. Coba ulangi.")
    return latest["proposal"], (response.text or "Jadwal berhasil disusun."), log
