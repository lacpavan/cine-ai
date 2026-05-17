import ast
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import urllib.error
import urllib.request

import pandas as pd

from database.db import get_db


CSV_PATH = Path(r"C:\Users\laris\Downloads\movies_metadata.csv.zip")
TMDB_POSTER_BASE = "https://image.tmdb.org/t/p/w500"


def parse_genres(value):
    try:
        items = ast.literal_eval(value) if isinstance(value, str) else []
    except (SyntaxError, ValueError):
        items = []
    genres = [item.get("name", "").strip() for item in items if isinstance(item, dict)]
    return ", ".join(genre for genre in genres if genre) or "Sem gênero"


def parse_year(value):
    if not isinstance(value, str) or len(value) < 4:
        return 0
    try:
        return int(value[:4])
    except ValueError:
        return 0


def poster_url(poster_path):
    return f"{TMDB_POSTER_BASE}{poster_path.strip()}"


def text_or_empty(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def is_valid_poster(url):
    try:
        request = urllib.request.Request(
            url,
            method="GET",
            headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-0"},
        )
        with urllib.request.urlopen(request, timeout=8) as response:
            content_type = response.headers.get("Content-Type", "")
            return response.status in {200, 206} and content_type.startswith("image/")
    except (urllib.error.URLError, TimeoutError, ValueError):
        return False


def filter_valid_posters(df, target=1200, workers=24):
    valid_indexes = []
    candidates = df.head(max(target * 8, target)).copy()

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(is_valid_poster, poster_url(row.poster_path)): index
            for index, row in candidates.iterrows()
        }
        for future in as_completed(futures):
            if future.result():
                valid_indexes.append(futures[future])
                if len(valid_indexes) >= target:
                    break

    return df.loc[valid_indexes].sort_values(["vote_count", "popularity"], ascending=False)


def replace_movies_from_metadata(csv_path=CSV_PATH, target=1200, validate_posters=True):
    if not Path(csv_path).exists():
        return {"imported": 0, "message": "Arquivo movies_metadata.csv.zip não encontrado."}

    columns = [
        "id",
        "imdb_id",
        "title",
        "original_title",
        "overview",
        "genres",
        "release_date",
        "poster_path",
        "tagline",
        "vote_average",
        "vote_count",
        "popularity",
    ]
    df = pd.read_csv(csv_path, compression="zip", usecols=columns, low_memory=False)
    df = df.dropna(subset=["id", "title"])
    df = df[df["poster_path"].notna()]
    df = df[df["poster_path"].astype(str).str.strip() != ""]
    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df = df.dropna(subset=["id"]).drop_duplicates(subset=["id"])
    df["movie_id"] = df["id"].astype(int)
    df["ano"] = df["release_date"].apply(parse_year)
    df["genero"] = df["genres"].apply(parse_genres)
    df["vote_average"] = pd.to_numeric(df["vote_average"], errors="coerce").fillna(0)
    df["vote_count"] = pd.to_numeric(df["vote_count"], errors="coerce").fillna(0)
    df["popularity"] = pd.to_numeric(df["popularity"], errors="coerce").fillna(0)
    df = df[df["title"].astype(str).str.strip() != ""]
    df = df.sort_values(["vote_count", "popularity"], ascending=False)
    if validate_posters:
        df = filter_valid_posters(df, target=target)
    elif target:
        df = df.head(target)

    records = []
    for row in df.itertuples(index=False):
        title = text_or_empty(row.title)
        overview = text_or_empty(row.overview) or "Sinopse não informada nesta base de dados."
        tagline = text_or_empty(row.tagline)
        original_title = text_or_empty(row.original_title)
        imdb_id = text_or_empty(row.imdb_id) or None
        keywords = " ".join(
            part
            for part in [row.genero, tagline, original_title]
            if part and part != title
        )
        records.append(
            (
                imdb_id,
                title,
                row.genero,
                overview,
                int(row.ano),
                poster_url(row.poster_path),
                keywords,
                "",
                "",
                f"https://www.imdb.com/title/{imdb_id}" if imdb_id else "",
                "movies_metadata",
                round(float(row.vote_average) / 2, 2),
            )
        )

    db = get_db()
    db.execute("DELETE FROM favorites")
    db.execute("DELETE FROM ratings")
    db.execute("DELETE FROM movies")
    db.execute("DELETE FROM sqlite_sequence WHERE name IN ('movies', 'ratings', 'favorites')")
    db.executemany(
        """
        INSERT INTO movies (
            imdb_id, titulo, genero, descricao, ano, poster_url, palavras_chave,
            diretor, elenco, imdb_link, origem, criado_por, nota_media
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
        """,
        records,
    )
    db.commit()
    return {"imported": len(records), "message": "Filmes substituídos pela base movies_metadata."}
