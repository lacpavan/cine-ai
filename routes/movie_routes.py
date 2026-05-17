from math import ceil
from html import escape
from textwrap import wrap

from flask import Blueprint, Response, flash, redirect, render_template, request, session, url_for

from models.movie import Movie
from models.recommender import MovieRecommender
from routes.auth_routes import login_required


movie_bp = Blueprint("movies", __name__)


POSTER_PALETTES = [
    ("#07110f", "#00c46a", "#dff9eb"),
    ("#100b0b", "#ff9f1c", "#fff0d1"),
    ("#0b1018", "#49b6ff", "#e4f5ff"),
    ("#120d14", "#ef476f", "#ffe0e8"),
    ("#10120d", "#b7e36b", "#f1ffd8"),
    ("#101010", "#d9d9d9", "#ffffff"),
]


def movie_form_data():
    return {
        "titulo": request.form.get("titulo", "").strip(),
        "genero": request.form.get("genero", "").strip(),
        "descricao": request.form.get("descricao", "").strip(),
        "ano": int(request.form.get("ano") or 0),
        "poster_url": request.form.get("poster_url", "").strip(),
        "palavras_chave": request.form.get("palavras_chave", "").strip(),
        "diretor": request.form.get("diretor", "").strip(),
        "elenco": request.form.get("elenco", "").strip(),
        "imdb_link": request.form.get("imdb_link", "").strip(),
        "criado_por": session.get("user"),
    }


def poster_lines(text, width=18, max_lines=4):
    lines = []
    for part in wrap(text, width=width):
        lines.append(part)
        if len(lines) == max_lines:
            break
    return lines or ["CineAI"]


def render_generated_poster(movie):
    movie_id = movie["id"]
    bg, accent, fg = POSTER_PALETTES[movie_id % len(POSTER_PALETTES)]
    title_lines = poster_lines(movie["titulo"].upper(), width=15, max_lines=4)
    genre = escape((movie["genero"] or "Cinema").split(",")[0].strip())
    year = escape(str(movie["ano"]))
    rating = escape(f"{float(movie['nota_media']):.1f}")

    title_svg = "\n".join(
        f'<text x="40" y="{178 + index * 48}" class="title">{escape(line)}</text>'
        for index, line in enumerate(title_lines)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="600" viewBox="0 0 400 600" role="img" aria-label="Pôster de {escape(movie['titulo'])}">
    <defs>
        <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stop-color="{bg}"/>
            <stop offset="1" stop-color="#050706"/>
        </linearGradient>
        <radialGradient id="halo" cx="68%" cy="18%" r="72%">
            <stop offset="0" stop-color="{accent}" stop-opacity="0.52"/>
            <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
        </radialGradient>
    </defs>
    <rect width="400" height="600" fill="url(#bg)"/>
    <rect width="400" height="600" fill="url(#halo)"/>
    <circle cx="330" cy="88" r="82" fill="{accent}" opacity="0.13"/>
    <circle cx="64" cy="520" r="120" fill="{accent}" opacity="0.1"/>
    <path d="M0 430 C82 388 136 470 218 426 C304 379 344 408 400 366 L400 600 L0 600 Z" fill="{accent}" opacity="0.18"/>
    <rect x="24" y="24" width="352" height="552" rx="18" fill="none" stroke="{accent}" stroke-opacity="0.72" stroke-width="3"/>
    <text x="40" y="76" class="label">CINEAI SELECTION</text>
    <text x="40" y="116" class="meta">{genre} · {year}</text>
    {title_svg}
    <text x="40" y="494" class="label">CINEAI METADATA</text>
    <text x="40" y="538" class="score">★ {rating}</text>
    <style>
        .label {{ fill: {accent}; font: 700 16px Arial, sans-serif; letter-spacing: 3px; }}
        .meta {{ fill: {fg}; font: 700 22px Arial, sans-serif; opacity: 0.86; }}
        .title {{ fill: {fg}; font: 900 40px Arial, sans-serif; letter-spacing: 0; }}
        .score {{ fill: {fg}; font: 900 34px Arial, sans-serif; }}
    </style>
</svg>"""


@movie_bp.route("/posters/<int:movie_id>.svg")
def generated_poster(movie_id):
    movie = Movie.find(movie_id)
    if not movie:
        return Response(status=404)
    return Response(render_generated_poster(movie), mimetype="image/svg+xml")


@movie_bp.route("/posters/imdb-<imdb_id>.svg")
def generated_imdb_poster(imdb_id):
    from database.db import get_db

    movie = get_db().execute("SELECT * FROM movies WHERE imdb_id = ?", (imdb_id,)).fetchone()
    if not movie:
        return Response(status=404)
    return Response(render_generated_poster(movie), mimetype="image/svg+xml")


@movie_bp.route("/")
def home():
    featured = Movie.featured(5)
    recent, _ = Movie.all(per_page=8)
    return render_template("home.html", featured=featured, movies=recent)


@movie_bp.route("/explorar")
def explore():
    query = request.args.get("q", "").strip()
    genre = request.args.get("genero", "").strip()
    page = max(int(request.args.get("page", 1)), 1)
    movies, total = Movie.all(query=query, genre=genre, page=page, per_page=10)
    pages = max(ceil(total / 10), 1)
    return render_template(
        "explore.html",
        movies=movies,
        genres=Movie.genres(),
        query=query,
        selected_genre=genre,
        page=page,
        pages=pages,
    )


@movie_bp.route("/meus-filmes")
@login_required
def my_movies():
    query = request.args.get("q", "").strip()
    page = max(int(request.args.get("page", 1)), 1)
    movies, total = Movie.all(query=query, owner=session.get("user"), page=page, per_page=10)
    pages = max(ceil(total / 10), 1)
    return render_template(
        "my_movies.html",
        movies=movies,
        query=query,
        page=page,
        pages=pages,
        total=total,
    )


@movie_bp.route("/filmes/novo", methods=["GET", "POST"])
@login_required
def create_movie():
    if request.method == "POST":
        Movie.create(movie_form_data())
        flash("Filme cadastrado com sucesso.", "success")
        return redirect(url_for("movies.explore"))
    return render_template("form.html", movie=None)


@movie_bp.route("/filmes/<int:movie_id>")
def detail(movie_id):
    movie = Movie.find(movie_id)
    if not movie:
        flash("Filme não encontrado.", "error")
        return redirect(url_for("movies.explore"))
    recommendations = MovieRecommender().recommend(movie_id)
    return render_template("detail.html", movie=movie, recommendations=recommendations)


@movie_bp.route("/filmes/<int:movie_id>/editar", methods=["GET", "POST"])
@login_required
def edit_movie(movie_id):
    movie = Movie.find(movie_id)
    if not movie:
        flash("Filme não encontrado.", "error")
        return redirect(url_for("movies.explore"))
    if not Movie.can_edit(movie, session.get("user")):
        flash("Você só pode editar filmes cadastrados por você.", "error")
        return redirect(url_for("movies.detail", movie_id=movie_id))
    if request.method == "POST":
        Movie.update(movie_id, movie_form_data())
        flash("Filme atualizado com sucesso.", "success")
        return redirect(url_for("movies.detail", movie_id=movie_id))
    return render_template("form.html", movie=movie)


@movie_bp.route("/filmes/<int:movie_id>/excluir", methods=["POST"])
@login_required
def delete_movie(movie_id):
    movie = Movie.find(movie_id)
    if not movie:
        flash("Filme não encontrado para exclusão.", "error")
    elif not Movie.can_delete(movie, session.get("user")):
        flash("Você só pode excluir filmes cadastrados por você.", "error")
    else:
        Movie.delete(movie_id)
        flash("Filme excluído com sucesso.", "success")
    return redirect(request.form.get("next") or url_for("movies.explore"))


@movie_bp.route("/filmes/<int:movie_id>/avaliar", methods=["POST"])
def rate_movie(movie_id):
    score = int(request.form.get("nota", 0))
    if 1 <= score <= 5:
        Movie.rate(movie_id, score)
        flash("Avaliação registrada.", "success")
    return redirect(url_for("movies.detail", movie_id=movie_id))


@movie_bp.route("/filmes/<int:movie_id>/favorito", methods=["POST"])
def favorite_movie(movie_id):
    Movie.toggle_favorite(movie_id)
    next_page = request.form.get("next") or url_for("movies.explore")
    return redirect(next_page)


@movie_bp.route("/favoritos")
def favorites():
    movies, _ = Movie.all(only_favorites=True, per_page=100)
    return render_template("favorites.html", movies=movies)


@movie_bp.route("/sobre")
def about():
    return render_template("about.html")


@movie_bp.route("/equipe")
def team():
    return render_template("team.html")


@movie_bp.route("/recomendacoes")
def recommendations():
    base_id = request.args.get("movie_id", type=int)
    movies, _ = Movie.all(per_page=100)
    selected = Movie.find(base_id) if base_id else (movies[0] if movies else None)
    recs = MovieRecommender().recommend(selected["id"]) if selected else []
    return render_template("recommendations.html", movies=movies, selected=selected, recommendations=recs)
