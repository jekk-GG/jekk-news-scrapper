import streamlit as st
import feedparser
import pandas as pd
import requests
from datetime import datetime, timedelta, timezone
from urllib.parse import quote


# =====================================================
# PAGE CONFIG
# =====================================================
st.set_page_config(
    page_title="News RSS Scraper",
    page_icon="📰",
    layout="wide"
)
st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #f5f7fa;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #1e293b;
}

/* Sidebar text */
/* Sidebar heading */
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: #ffffff !important;
}

/* Semua label widget */
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label {
    color: #ffffff !important;
    font-weight: 600 !important;
}

/* Header card */
.main-title {
    background: linear-gradient(90deg,#2563eb,#06b6d4);
    padding: 20px;
    border-radius: 12px;
    color: white;
    margin-bottom: 20px;
    box-shadow: 0px 4px 12px rgba(0,0,0,0.15);
}

/* Search button */
.stButton > button {
    width: 100%;
    background-color: #2563eb;
    color: white;
    border-radius: 8px;
    border: none;
    height: 45px;
    font-weight: bold;
}

.stButton > button:hover {
    background-color: #1d4ed8;
}

/* Dataframe */
[data-testid="stDataFrame"] {
    border-radius: 10px;
    overflow: hidden;
}

/* Footer */
.footer {
    text-align: center;
    padding: 20px;
    margin-top: 50px;
    color: #64748b;
    font-size: 14px;
}
/* Text input */
.stTextInput input {
    color: black !important;
    font-weight: 500;
}

/* Dropdown select */
.stSelectbox div[data-baseweb="select"] {
    color: black !important;
}

/* Isi dropdown yang dipilih */
.stSelectbox span {
    color: black !important;
}
/* Streamlit selectbox */
div[data-baseweb="select"] * {
    color: #111827 !important;
}

/* Selected value */
div[data-baseweb="select"] {
    color: #111827 !important;
    background-color: white !important;
}
</style>
""", unsafe_allow_html=True)

st.title("📰 News RSS Scraper")
st.write("Search news from Google News RSS")


# =====================================================
# LANGUAGE OPTIONS
# =====================================================
LANGUAGE_OPTIONS = {
    "English": {
        "hl": "en-US",
        "gl": "US",
        "ceid": "US:en"
    },
    "Indonesia": {
        "hl": "id",
        "gl": "ID",
        "ceid": "ID:id"
    },
    "Japanese": {
        "hl": "ja",
        "gl": "JP",
        "ceid": "JP:ja"
    },
    "Chinese": {
        "hl": "zh-CN",
        "gl": "CN",
        "ceid": "CN:zh-Hans"
    },
    "Arabic": {
        "hl": "ar",
        "gl": "SA",
        "ceid": "SA:ar"
    }
}


# =====================================================
# GOOGLE NEWS RSS URL BUILDER
# =====================================================
def build_google_news_rss(keyword, language_config):
    keyword = quote(keyword)

    url = (
        f"https://news.google.com/rss/search?"
        f"q={keyword}"
        f"&hl={language_config['hl']}"
        f"&gl={language_config['gl']}"
        f"&ceid={language_config['ceid']}"
    )

    return url


# =====================================================
# FETCH NEWS
# =====================================================
def fetch_news(rss_url):

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(
        rss_url,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    feed = feedparser.parse(response.content)

    results = []

    for item in feed.entries:

        title = item.get("title", "")

        source = ""

        if hasattr(item, "source"):
            source = item.source.get("title", "")
        else:
            if " - " in title:
                source = title.split(" - ")[-1]

        published = item.get("published", "")
        link = item.get("link", "")

        published_parsed = item.get("published_parsed")

        if published_parsed:
            published_dt = datetime(*published_parsed[:6], tzinfo=timezone.utc)
        else:
            published_dt = None

        results.append({
            "Title": title,
            "Source": source,
            "Published": published,
            "Published_DT": published_dt,
            "Link": link
        })

    return results


# =====================================================
# TIME FILTER
# =====================================================
def filter_by_days(news_list, days):

    if days == 0:
        return news_list

    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    filtered = []

    for item in news_list:
        dt = item["Published_DT"]

        if dt and dt >= cutoff:
            filtered.append(item)

    return filtered


# =====================================================
# SIDEBAR
# =====================================================
with st.sidebar:

    st.header("Search Criteria")

    keyword = st.text_input(
        "Keyword",
        value="artificial intelligence"
    )

    language = st.selectbox(
        "Language",
        list(LANGUAGE_OPTIONS.keys())
    )

    time_options = {
        "Last 24 Hours": 1,
        "Last 7 Days": 7,
        "Last 30 Days": 30,
        "Last 90 Days": 90
    }

    selected_time = st.selectbox(
        "Time Range",
        list(time_options.keys())
    )

    days_option = time_options[selected_time]

    max_results = st.selectbox(
        "Max Results",
        [10, 25, 50, 100],
        index=1
    )

    search_button = st.button(
        "Search News",
        use_container_width=True
    )


# =====================================================
# MAIN
# =====================================================
if search_button:

    try:

        with st.spinner("Fetching news..."):

            lang_cfg = LANGUAGE_OPTIONS[language]

            rss_url = build_google_news_rss(
                keyword,
                lang_cfg
            )

            news = fetch_news(rss_url)

            news = filter_by_days(
                news,
                days_option
            )

            news = news[:max_results]

            if len(news) == 0:
                st.warning("No news found.")
                st.stop()

            df = pd.DataFrame(news)

            display_df = df[
                [
                    "Title",
                    "Source",
                    "Published",
                    "Link"
                ]
            ]

            st.success(
                f"{len(display_df)} news articles found"
            )

            st.dataframe(
                display_df,
                use_container_width=True
            )

            csv = display_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="📥 Download CSV",
                data=csv,
                file_name="news_results.csv",
                mime="text/csv"
            )

            st.subheader("News Links")

            for _, row in display_df.iterrows():

                st.markdown(
                    f"**{row['Title']}**"
                )

                st.write(
                    f"Source: {row['Source']}"
                )

                st.write(
                    f"Published: {row['Published']}"
                )

                st.markdown(
                    f"[Open Article]({row['Link']})"
                )

                st.divider()

    except Exception as e:

        st.error(
            f"Error: {str(e)}"
        )