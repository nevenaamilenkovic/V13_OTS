# OTS – simulacija ispita

Mini projekat koji radimo na času. Tok je isti kao na ispitu, samo su
aplikacije manje i ima manje testova.

| Folder / fajl | Šta je |
|---|---|
| `docs/Specifikacija_simulacije.docx` | Zahtevi i šta radimo |
| `docs/Test_plan.docx` | Primer gotovog test plana |
| `docs/Plan_bezbednosti_i_performansi.docx` | Primer gotovog plana |
| `docs/Bug_report_sablon.docx` | Šablon za prijavu bagova |
| `raf_forum/` | Python modul (jedinični testovi) |
| `web/` | Web aplikacija RAF Forum (Selenium testovi) |
| `mobile/RAF-Napojnica.apk` | Android aplikacija (Appium testovi) |
| `pokreni.py`, `rezerva/` | Lokalno pokretanje i rezervni API |

## Pokretanje

```
python -m venv venv
venv\Scripts\activate          (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python pokreni.py
```

Lokalna adresa: http://localhost:8000, prijava `sophiab` / `sophiabpass`.
Terminal sa serverom ostaje otvoren, a testovi se pokreću u drugom terminalu.

API: https://dummyjson.com (dokumentacija: https://dummyjson.com/docs).
Ako API nije dostupan: `python pokreni.py --rezerva`, a adresa API-ja je tada
http://localhost:8000/api.

Mobilna aplikacija: paket `rs.raf.napojnica`, početna aktivnost
`.GlavnaActivity`, Android 7.0 ili noviji.

## Izvor podataka 

`rezerva/podaci.json` sadrži podatke projekta DummyJSON
(https://github.com/Ovi/DummyJSON, MIT licenca, Muhammad Ovi).
