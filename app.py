"""
Aplicația Streamlit: configurarea paginii, bara laterală și navigarea.

Cum funcționează Streamlit, pe scurt: la ORICE interacțiune (click, bifă,
filtru schimbat) întregul script este rulat din nou, de sus în jos. De aceea
la fiecare rulare: 
(1) citim datele din JSON
(2) citim filtrele din bara laterală
(3) desenăm pagina aleasă.
"""

from __future__ import annotations

import datetime as dt

import streamlit as st

import storage
from storage import StorageError
from ui import components, dashboard, expenses, goals, meals

# Paginile aplicației: {titlu în meniu: funcția care desenează pagina}.
# Fiecare funcție primește aceleași argumente: (date, început, sfârșit, azi).
PAGES = {
    "📊 Panou general": dashboard.render,
    "💸 Cheltuieli": expenses.render,
    "🍽️ Mese": meals.render,
    "✅ Obiective": goals.render,
}


def main() -> None:
    st.set_page_config(page_title="Buget & Obiective", page_icon="💰", layout="wide")
    today = dt.date.today()

    try:
        data = storage.load_all()
    except StorageError as exc:
        # Fără date nu putem afișa nimic util: arătăm eroarea clar și oprim pagina.
        st.error(f"Datele nu au putut fi încărcate: {exc}")
        st.stop()

    components.show_flash()
    for warning in data.warnings:
        st.warning(warning)

    with st.sidebar:
        st.title("💰 Buget & Obiective")
        st.caption("Cheltuieli lunare, mese și obiective zilnice")
        page = st.radio("Navigare", list(PAGES), label_visibility="collapsed")
        st.divider()
        start, end = components.period_filter(today)
        st.divider()
        components.settings_panel(data.settings)
        components.data_tools(data)

    if start > end:
        st.error("Data de început trebuie să fie înaintea datei de sfârșit.")
        st.stop()

    PAGES[page](data, start, end, today)


# Streamlit rulează fișierul ca script principal, deci __name__ == "__main__".
if __name__ == "__main__":
    main()
