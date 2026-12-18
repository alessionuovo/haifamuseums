from pathlib import Path
from urllib.parse import quote, unquote
import hashlib

import pandas as pd
import requests
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="Haifa Art", layout="wide")
languages = ["Русский", "English", "עברית"]
left, right = st.columns([3, 2])
left.markdown("### ◒  HAIFA ART")
lang = languages.index(right.radio("Language", languages, horizontal=True,
                                    label_visibility="collapsed"))


def tr(ru, en, he):
    return (ru, en, he)[lang]


if lang == 2:
    st.html('<style>main, [data-testid="stMain"] {direction:rtl;text-align:right}</style>')

museums = {
    "Музей Мане-Каца": tr("Музей Мане-Каца", "Mane-Katz Museum", "מוזיאון מאנה־כץ"),
    "Музей Хехта": tr("Музей Хехта", "Hecht Museum", "מוזיאון הכט"),
    "Художественный музей": tr("Хайфский художественный музей", "Haifa Museum of Art", "מוזיאון חיפה לאמנות"),
}
fields = ["museum", "title", "artist", "date", "image", "work"]


@st.cache_data(ttl=86400, show_spinner=False)
def live_data():
    response = requests.get(
        "https://query.wikidata.org/sparql",
        params={"query": (ROOT / "haifa.rq").read_text(), "format": "json"},
        headers={"User-Agent": "HaifaArt/1.0 (https://github.com/alessionuovo/haifamuseums)"},
        timeout=(5, 60),
    )
    response.raise_for_status()
    rows = response.json()["results"]["bindings"]
    keys = ["museumLabel", "workLabel", "artistLabel", "date", "image", "work"]
    frame = pd.DataFrame([[r.get(k, {}).get("value", "") for k in keys]
                          for r in rows], columns=fields)
    if frame.empty:
        raise ValueError("Empty response")
    return frame.groupby("work", as_index=False).agg(
        lambda s: " | ".join(sorted(set(s) - {""})))


df = pd.read_csv(ROOT / "data/artworks.csv", names=fields, header=0, keep_default_na=False)
if st.sidebar.toggle(tr("Запросить Wikidata", "Query Wikidata", "שאילתת ויקינתונים")):
    try:
        with st.spinner("Wikidata…"):
            df = live_data()
    except (requests.RequestException, KeyError, ValueError, TypeError):
        st.warning(tr("Wikidata недоступна. Открыта копия CSV.",
                      "Wikidata unavailable. Using CSV.", "ויקינתונים אינו זמין. מוצג קובץ CSV."))
else:
    st.sidebar.caption(tr("Сохранённая выгрузка", "Saved snapshot", "עותק שמור") + " · Wikidata")

df["qid"] = df.work.str.split("/").str[-1]
df["year"] = df.date.str.extract(r"^(-?\d+)-")[0].fillna("")
df["artist"] = df.artist.str.replace(r"https?://\S+", "", regex=True)
df["museum"] = df.museum.replace(museums)
df = df.sort_values("image", ascending=False, kind="stable")


def picture(row):
    if not row.image:
        return
    name = unquote(row.image.split(" | ")[0].split("/")[-1]).replace(" ", "_")
    digest = hashlib.md5(name.encode()).hexdigest()
    file = quote(name)
    st.image(f"https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{file}",
             width="stretch")
    st.caption(f"[Wikimedia Commons ↗](https://commons.wikimedia.org/wiki/File:{file})")


def select(qid):
    if qid:
        st.query_params["work"] = qid
    else:
        st.query_params.clear()


item = df[df.qid == st.query_params.get("work", "")]
if not item.empty:
    row = item.iloc[0]
    st.button(tr("К каталогу", "Collection", "לאוסף"), on_click=select, args=(None,))
    art, info = st.columns(2)
    with art:
        if row.image:
            picture(row)
        else:
            st.info(tr("Нет репродукции", "No image", "אין תמונה"))
    with info:
        st.title(row.title)
        m = row.museum
        a = row.artist or tr("не указан", "unknown", "לא ידוע")
        y = row.year or "—"
        st.write(tr(f"Работа из коллекции «{m}» в Хайфе. Автор — {a}. Год — {y}.",
                    f"From the collection of the {m} in Haifa. Artist — {a}. Year — {y}.",
                    f"היצירה מאוסף {m} בחיפה. האמן — {a}. שנת יצירה — {y}."))
        st.caption(tr("Составлено автоматически", "Generated from data", "נוצר אוטומטית"))
        st.link_button("Wikidata ↗", "https://www.wikidata.org/wiki/" + row.qid)
    st.stop()

st.title(tr("Искусство Хайфы", "Art of Haifa", "אמנות בחיפה"))
search, location, photos = st.columns([3, 2, 1])
term = search.text_input(tr("Название, автор, год или ID", "Title, artist, year or ID", "שם, אמן, שנה או מזהה"))
museum = location.selectbox(tr("Музей", "Museum", "מוזיאון"),
                            [""] + sorted(df.museum.unique()),
                            format_func=lambda x: x or tr("Все музеи", "All museums", "כל המוזיאונים"))
if museum:
    df = df[df.museum == museum]
if photos.checkbox(tr("С фото", "With image", "עם תמונה")):
    df = df[df.image != ""]
if term.strip():
    text = df.title + " " + df.artist + " " + df.year + " " + df.qid
    df = df[text.str.contains(term.strip(), case=False, regex=False)]
st.caption(tr("Найдено", "Results", "תוצאות") + f" · {len(df)}")
size = 12
pages = max(1, (len(df) + size - 1) // size)
page = st.number_input(tr("Страница", "Page", "עמוד") + f" / {pages}", 1, pages)
start = (page - 1) * size
for i, row in enumerate(df.iloc[start:start + size].itertuples()):
    if i % 3 == 0:
        columns = st.columns(3)
    with columns[i % 3].container(border=True):
        picture(row)
        st.caption(row.museum)
        st.subheader(row.title)
        st.text(" · ".join(filter(None, [row.artist, row.year])))
        st.button(tr("Подробнее", "Details", "פרטים"), key=row.qid,
                  on_click=select, args=(row.qid,))
