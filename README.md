# 💰 Buget & Obiective

Aplicație web (Python + Streamlit) pentru gestiunea **cheltuielilor lunare**, a
**meselor zilnice** și a **obiectivelor zilnice**, cu categorii, filtrare pe
perioade, totaluri și medii calculate automat, grafice interactive și export
CSV/JSON.


---

## Funcționalități

| Modul | Ce poți face |
|---|---|
| **📊 Panou general** | Indicatori principali, progresul bugetului lunii curente, 4 grafice, top 5 cheltuieli |
| **💸 Cheltuieli** | Adaugă / editează / șterge; filtrează după perioadă, categorie și text; total, medie pe zi, cea mai mare cheltuială; grafic pe categorii și pe zile |
| **🍽️ Mese** | Jurnal de mese (mic dejun, prânz, cină, gustare) cu calorii; medie pe zi față de țintă; zile peste țintă |
| **✅ Obiective** | Lista de azi cu bifare rapidă, rata de realizare, zile complete, „seria” de zile consecutive, istoric filtrabil |
| **Comun** | Filtru global de perioadă (luna curentă, luna trecută, ultimele 7/30 zile, anul curent, interval personalizat), setări (buget lunar, țintă calorii), export CSV/JSON pe fiecare pagină, backup complet, resetare date demo |

La prima rulare se generează automat **date demonstrative** pentru ultimele ~75 de zile,
deci aplicația arată „plină” imediat.

---

## Structura proiectului

```
gestiune_personala/
├── main.py              # punct de intrare: `python main.py` pornește aplicația
├── app.py               # aplicația Streamlit: configurare, bara laterală, navigare
├── models.py            # dataclass-uri (Expense, Meal, Goal, Settings) + validare
├── services.py          # logica: filtre, perioade, totaluri, medii, CRUD (fără UI)
├── storage.py           # persistență JSON, date demo la prima rulare, export CSV/JSON
├── seed_data.py         # generatorul datelor demonstrative
├── ui/
│   ├── components.py    # elemente comune: formatare, filtru perioadă, setări, export
│   ├── charts.py        # graficele Plotly (stil și culori într-un singur loc)
│   ├── dashboard.py     # pagina „Panou general”
│   ├── expenses.py      # pagina „Cheltuieli”
│   ├── meals.py         # pagina „Mese”
│   └── goals.py         # pagina „Obiective”
├── tests/
│   └── test_app.py      # 18 teste automate (unittest) pentru modele, calcule, stocare
├── data/                # fișierele JSON (create automat la prima rulare)
├── .streamlit/
│   └── config.toml      # tema vizuală (culori, font)
├── requirements.txt
└── README.md
```

---

## Instalare și rulare

Necesită **Python 3.10+**.

```bash
# 1. Intră în folderul proiectului
cd C:\Users\[User]\Desktop\App

# 2. Creează și activează un mediu virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

# 3. Instalează dependențele
pip install -r requirements.txt

# 4. Pornește aplicația (se deschide automat în browser, la http://localhost:8501)
python main.py
```

Alternativ, comanda standard Streamlit: `streamlit run app.py`.

**Rularea testelor:**

```bash
python -m unittest -v
```

**Repornire de la zero:** șterge fișierele din `data/` sau folosește butonul
„🔄 Resetează datele demo” din bara laterală.

---

## Dependențe

| Pachet | De ce |
|---|---|
| `streamlit` | interfața web: formulare, tabele, filtre, butoane de descărcare |
| `pandas` | tabelele afișate (`st.dataframe` lucrează cu DataFrame-uri) |
| `plotly` | grafice interactive (hover, zoom) |

Restul (`json`, `csv`, `dataclasses`, `datetime`, `unittest`) este din biblioteca standard Python.

---

## Cum funcționează / puncte cheie pentru prezentare

### 1. Arhitectura pe straturi

```
 ui/*.py  ──►  services.py  ──►  models.py
   │                               ▲
   └──────────►  storage.py  ──────┘  (JSON pe disc)
```

* **models.py**: *ce* date avem. Fiecare înregistrare e un `dataclass`, iar validarea
  se face în `__post_init__`: un obiect invalid (sumă negativă, categorie inexistentă)
  **nici nu poate fi creat**.
* **services.py**: *ce calculăm*. Funcții „pure” (primesc liste, întorc rezultate),
  fără Streamlit și fără fișiere, deci sunt ușor de testat și de refolosit.
* **storage.py**: *unde salvăm*. Singurul modul care atinge discul.
* **ui/**: *cum arată*. Doar afișare și preluarea datelor introduse de utilizator.

Dacă am vrea mâine o interfață Tkinter sau Flask, am rescrie doar `ui/` și `app.py`.

### 2. De ce Streamlit
Tema cere tabele, filtre și grafice. Streamlit le oferă direct din Python
(`st.dataframe`, `st.date_input`, `st.download_button`), fără HTML/CSS/JavaScript,
deci tot codul rămâne Python. **Modelul de execuție:** la orice interacțiune
scriptul `app.py` rulează din nou de sus în jos: citește datele, citește filtrele,
desenează pagina.

### 3. Fluxul unei operații (de ex. „Adaugă cheltuială”)
1. Utilizatorul completează formularul (`ui/expenses.py`).
2. Se creează `Expense(...)`. Dacă datele sunt invalide, `ValueError` → mesaj de eroare
   în pagină, iar formularul **păstrează** ce s-a scris.
3. `services.add_record()` întoarce o listă **nouă** (nu o modifică pe cea veche).
4. `storage.save_expenses()` scrie fișierul JSON.
5. `st.rerun()` redesenează pagina cu datele noi, apoi apare o notificare (toast).

### 4. Decizii tehnice care merită menționate
* **JSON în loc de bază de date**: text lizibil, fără instalări, suficient pentru volumul unei persoane.
* **Scriere atomică** (`storage._write_json`): se scrie într-un fișier `.tmp`, apoi se
  redenumește, deci o oprire bruscă nu corupe datele.
* **Fără erori „înghițite”**: un fișier JSON corupt e păstrat ca `*.corupt-<dată>.json`
  și utilizatorul e anunțat; înregistrările invalide sunt sărite, dar raportate.
* **Media pe zi corectă**: pentru „Luna curentă” pe 10 ale lunii se împarte la 10 zile,
  nu la 30 (`services.elapsed_days`).
* **Media caloriilor** se face doar pe zilele cu mese notate (zilele goale sunt
  necompletate, nu zile fără mâncare).
* **Seria de obiective** (`services.current_streak`): un mic algoritm care numără
  înapoi zilele consecutive cu toate obiectivele bifate.
* **Export CSV cu `utf-8-sig`**, ca Excel să afișeze corect diacriticele.
* **Date demo relative la ziua curentă** și cu seed aleator fix, deci sunt reproductibile.
* **Teste automate** cu `unittest`; testele de stocare rulează într-un folder temporar,
  nu ating datele reale.

### 5. Idei de extindere (dacă vi se cere)
* stocare în SQLite (doar `storage.py` s-ar schimba);
* bugete pe categorii;
* import CSV din extrasul bancar;
* autentificare pentru mai mulți utilizatori.
