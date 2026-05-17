from database.db import get_db


class Movie:
    @staticmethod
    def all(query=None, genre=None, only_favorites=False, owner=None, page=1, per_page=8):
        db = get_db()
        clauses = []
        params = []

        if query:
            like = f"%{query.strip()}%"
            clauses.append(
                """
                (
                    titulo LIKE ? OR genero LIKE ? OR descricao LIKE ? OR
                    palavras_chave LIKE ? OR diretor LIKE ? OR elenco LIKE ?
                )
                """
            )
            params.extend([like, like, like, like, like, like])

        if genre:
            clauses.append("genero LIKE ?")
            params.append(f"%{genre}%")

        if only_favorites:
            clauses.append("favorito = 1")

        if owner:
            clauses.append("criado_por = ?")
            params.append(owner)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        offset = (page - 1) * per_page

        movies = db.execute(
            f"""
            SELECT * FROM movies
            {where}
            ORDER BY nota_media DESC, titulo ASC
            LIMIT ? OFFSET ?
            """,
            (*params, per_page, offset),
        ).fetchall()
        total = db.execute(f"SELECT COUNT(*) FROM movies {where}", params).fetchone()[0]
        return movies, total

    @staticmethod
    def featured(limit=5):
        return get_db().execute(
            "SELECT * FROM movies ORDER BY nota_media DESC, ano DESC LIMIT ?", (limit,)
        ).fetchall()

    @staticmethod
    def find(movie_id):
        return get_db().execute("SELECT * FROM movies WHERE id = ?", (movie_id,)).fetchone()

    @staticmethod
    def create(data):
        db = get_db()
        db.execute(
            """
            INSERT INTO movies (
                titulo, genero, descricao, ano, poster_url, palavras_chave,
                diretor, elenco, imdb_link, origem, criado_por
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'manual', ?)
            """,
            (
                data["titulo"],
                data["genero"],
                data["descricao"],
                data["ano"],
                data["poster_url"],
                data["palavras_chave"],
                data["diretor"],
                data["elenco"],
                data["imdb_link"],
                data["criado_por"],
            ),
        )
        db.commit()

    @staticmethod
    def update(movie_id, data):
        db = get_db()
        db.execute(
            """
            UPDATE movies
            SET titulo = ?, genero = ?, descricao = ?, ano = ?, poster_url = ?,
                palavras_chave = ?, diretor = ?, elenco = ?, imdb_link = ?
            WHERE id = ?
            """,
            (
                data["titulo"],
                data["genero"],
                data["descricao"],
                data["ano"],
                data["poster_url"],
                data["palavras_chave"],
                data["diretor"],
                data["elenco"],
                data["imdb_link"],
                movie_id,
            ),
        )
        db.commit()

    @staticmethod
    def delete(movie_id):
        db = get_db()
        db.execute("DELETE FROM movies WHERE id = ?", (movie_id,))
        db.commit()

    @staticmethod
    def can_delete(movie, user):
        return bool(movie and user and movie["criado_por"] == user)

    @staticmethod
    def can_edit(movie, user):
        return bool(movie and user and movie["criado_por"] == user)

    @staticmethod
    def rate(movie_id, score):
        db = get_db()
        db.execute("INSERT INTO ratings (movie_id, nota) VALUES (?, ?)", (movie_id, score))
        avg = db.execute("SELECT AVG(nota) FROM ratings WHERE movie_id = ?", (movie_id,)).fetchone()[0]
        db.execute("UPDATE movies SET nota_media = ? WHERE id = ?", (round(avg, 2), movie_id))
        db.commit()

    @staticmethod
    def toggle_favorite(movie_id):
        db = get_db()
        movie = Movie.find(movie_id)
        if movie["favorito"]:
            db.execute("DELETE FROM favorites WHERE movie_id = ?", (movie_id,))
            db.execute("UPDATE movies SET favorito = 0 WHERE id = ?", (movie_id,))
        else:
            db.execute("INSERT OR IGNORE INTO favorites (movie_id) VALUES (?)", (movie_id,))
            db.execute("UPDATE movies SET favorito = 1 WHERE id = ?", (movie_id,))
        db.commit()

    @staticmethod
    def genres():
        rows = get_db().execute("SELECT genero FROM movies ORDER BY genero").fetchall()
        unique = set()
        for row in rows:
            for genre in row["genero"].split(","):
                cleaned = genre.strip()
                if cleaned:
                    unique.add(cleaned)
        return sorted(unique)
