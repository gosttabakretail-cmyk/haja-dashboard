import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# Настройка страницы (темная тема как на ваших картинках)
st.set_page_config(page_title="Мой Дашборд", layout="wide", theme="dark")

st.title("📊 Аналитическая панель")

# --- ЗАГРУЗКА ДАННЫХ ---
data_dir = Path("data")
csv_files = list(data_dir.glob("*.csv"))

if not csv_files:
    st.error("❌ Ошибка: Папка 'data' пуста! Положите туда ваши CSV файлы.")
    st.stop()

@st.cache_data(ttl=300)
def load_all_data():
    dfs = {}
    for file in csv_files:
        try:
            # Пытаемся прочитать файл. Если ошибка кодировки - пробуем другую
            for enc in ['utf-8', 'cp1251']: 
                try:
                    df = pd.read_csv(file, encoding=enc)
                    dfs[file.stem] = df
                    break
                except UnicodeDecodeError:
                    continue
        except Exception as e:
            st.warning(f"Не удалось загрузить {file.name}: {e}")
    return dfs

dfs = load_all_data()

# --- ИНТЕРФЕЙС (Боковая панель) ---
with st.sidebar:
    st.header("📂 Выбор данных")
    # Список файлов из папки data
    selected_file = st.selectbox("Выберите файл с данными", list(dfs.keys()))
    df = dfs[selected_file]
    
    st.subheader("Настройки графика")
    # Ищем числовые колонки для графика
    numeric_cols = df.select_dtypes(include=['float64', 'int64']).columns.tolist()
    # Ищем колонки с датами (или текстом, где могут быть даты)
    date_cols = df.select_dtypes(include=['object', 'datetime64[ns]']).columns.tolist()
    
    if numeric_cols:
        metric = st.selectbox("Какую метрику показать?", numeric_cols, index=0)
    else:
        st.warning("Нет числовых колонок для графика!")
        metric = None
        
    # Простая логика: если в названии колонки есть 'date' или 'time', считаем её датой
    date_col = None
    for col in date_cols:
        if 'date' in col.lower() or 'time' in col.lower() or 'день' in col.lower():
            date_col = col
            break
    if not date_col and date_cols:
        date_col = date_cols # Берем первую попавшуюся, если не нашли по названию

# --- ОСНОВНАЯ ЧАСТЬ (Карточки и Графики) ---
if metric:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Всего записей", f"{len(df):,}")
    col2.metric("Сумма", f"{df[metric].sum():,.2f}")
    col3.metric("Среднее", f"{df[metric].mean():,.2f}")
    col4.metric("Максимум", f"{df[metric].max():,.2f}")

    st.divider()

    # Строим график
    if date_col:
        try:
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df_plot = df.dropna(subset=[date_col])
            fig = px.line(df_plot, x=date_col, y=metric, title=f"Динамика: {metric}", markers=True, color_discrete_sequence=["#6C5CE7"])
            st.plotly_chart(fig, use_container_width=True)
        except Exception:
            st.warning("Не удалось построить график по датам. Проверьте формат колонки с датой.")
    else:
        st.warning("Колонка с датой не найдена. Строим простой график распределения.")
        fig = px.bar(df, y=metric, title=f"Распределение: {metric}", color_discrete_sequence=["#00cec9"])
        st.plotly_chart(fig, use_container_width=True)

# Таблица данных (можно свернуть)
with st.expander("📋 Посмотреть сырые данные"):
    st.dataframe(df)
