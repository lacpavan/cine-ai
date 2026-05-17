import sqlite3
from pathlib import Path

from flask import current_app, g


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    imdb_id TEXT,
    titulo TEXT NOT NULL,
    genero TEXT NOT NULL,
    descricao TEXT NOT NULL,
    ano INTEGER NOT NULL,
    poster_url TEXT NOT NULL,
    palavras_chave TEXT NOT NULL DEFAULT '',
    diretor TEXT NOT NULL DEFAULT '',
    elenco TEXT NOT NULL DEFAULT '',
    imdb_link TEXT NOT NULL DEFAULT '',
    origem TEXT NOT NULL DEFAULT 'manual',
    criado_por TEXT,
    nota_media REAL NOT NULL DEFAULT 0,
    favorito INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movie_id INTEGER NOT NULL,
    nota INTEGER NOT NULL CHECK (nota BETWEEN 1 AND 5),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (movie_id) REFERENCES movies (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movie_id INTEGER NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (movie_id) REFERENCES movies (id) ON DELETE CASCADE
);
"""


MOCK_MOVIES = [
    (
        "Interestelar",
        "Ficção científica, Drama",
        "Um grupo de exploradores viaja por um buraco de minhoca para encontrar um novo lar para a humanidade.",
        2014,
        "https://image.tmdb.org/t/p/w500/nCbkOyOMTEwlEV0LtCOvCnwEONA.jpg",
        "espaço tempo família NASA buraco de minhoca",
    ),
    (
        "A Chegada",
        "Ficção científica, Mistério",
        "Uma linguista tenta se comunicar com visitantes alienígenas enquanto o mundo se aproxima de um conflito global.",
        2016,
        "https://image.tmdb.org/t/p/w500/x2FJsf1ElAgr63Y3PNPtJrcmpoe.jpg",
        "linguagem alienígenas comunicação tempo contato",
    ),
    (
        "Parasita",
        "Drama, Suspense",
        "Uma família pobre se infiltra na rotina de uma família rica, revelando desigualdades e segredos perigosos.",
        2019,
        "https://image.tmdb.org/t/p/w500/igw938inb6Fy0YVcwIyxQ7Lu5FO.jpg",
        "classe social família coreia suspense desigualdade",
    ),
    (
        "Clube da Luta",
        "Drama, Suspense",
        "Um homem desencantado encontra um vendedor carismático e cria um clube secreto que foge do controle.",
        1999,
        "https://image.tmdb.org/t/p/w500/r3pPehX4ik8NLYPpbDRAh0YRtMb.jpg",
        "identidade consumo caos psicológico urbano",
    ),
    (
        "Cidade de Deus",
        "Crime, Drama",
        "Na periferia do Rio de Janeiro, jovens crescem entre escolhas difíceis, violência e ambição.",
        2002,
        "https://image.tmdb.org/t/p/w500/k7eYdWvhYQyRQoU2TB2A2Xu2TfD.jpg",
        "favela crime Brasil juventude fotografia",
    ),
    (
        "O Poderoso Chefão",
        "Crime, Drama",
        "A família Corleone enfrenta guerras internas e externas enquanto Michael assume um destino criminoso.",
        1972,
        "https://image.tmdb.org/t/p/w500/oJagOzBu9Rdd9BrciseCm3U3MCU.jpg",
        "máfia família poder crime legado",
    ),
    (
        "Mad Max: Estrada da Fúria",
        "Ação, Aventura",
        "Em um deserto pós-apocalíptico, Furiosa e Max fogem de um tirano em uma perseguição explosiva.",
        2015,
        "https://image.tmdb.org/t/p/w500/8tZYtuWezp8JbcsvHYO0O46tFbo.jpg",
        "deserto ação perseguição sobrevivência distopia",
    ),
    (
        "Her",
        "Romance, Ficção científica",
        "Um escritor solitário desenvolve uma relação afetiva com um sistema operacional inteligente.",
        2013,
        "https://image.tmdb.org/t/p/w500/eCOtqtfvn7mxGl6nfmq4b1exJRc.jpg",
        "inteligência artificial amor solidão tecnologia futuro",
    ),
    (
        "O Grande Hotel Budapeste",
        "Comédia, Aventura",
        "Um concierge e seu aprendiz se envolvem em roubo, herança e fuga num hotel europeu cheio de estilo.",
        2014,
        "https://image.tmdb.org/t/p/w500/eWdyYQreja6JGCzqHWXpWHDrrPo.jpg",
        "hotel humor aventura europa simetria",
    ),
    (
        "Blade Runner 2049",
        "Ficção científica, Suspense",
        "Um blade runner descobre um segredo capaz de transformar a relação entre humanos e replicantes.",
        2017,
        "https://image.tmdb.org/t/p/w500/gajva2L0rPYkEWjzgFlBXCAVBE5.jpg",
        "replicantes futuro noir memória identidade",
    ),
]


def get_db():
    if "db" not in g:
        db_path = Path(current_app.config["DATABASE"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    migrate_movies_table(db)
    seed_users(db)
    count = db.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
    if count == 0:
        db.executemany(
            """
            INSERT INTO movies (titulo, genero, descricao, ano, poster_url, palavras_chave)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            MOCK_MOVIES,
        )
        seed_ratings(db)
        db.commit()
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_movies_imdb_id ON movies (imdb_id)")
    db.commit()


def migrate_movies_table(db):
    existing_columns = {
        row["name"] for row in db.execute("PRAGMA table_info(movies)").fetchall()
    }
    columns = {
        "imdb_id": "TEXT",
        "diretor": "TEXT NOT NULL DEFAULT ''",
        "elenco": "TEXT NOT NULL DEFAULT ''",
        "imdb_link": "TEXT NOT NULL DEFAULT ''",
        "origem": "TEXT NOT NULL DEFAULT 'manual'",
        "criado_por": "TEXT",
    }
    for column, definition in columns.items():
        if column not in existing_columns:
            db.execute(f"ALTER TABLE movies ADD COLUMN {column} {definition}")


def seed_users(db):
    from werkzeug.security import generate_password_hash

    exists = db.execute("SELECT id FROM users WHERE username = ?", ("admin",)).fetchone()
    if exists:
        return
    db.execute(
        """
        INSERT INTO users (username, email, password_hash)
        VALUES (?, ?, ?)
        """,
        ("admin", "admin@cineai.com", generate_password_hash("cineai123")),
    )



def seed_ratings(db):
    ratings = {
        1: [5, 5, 4],
        2: [5, 4, 4],
        3: [5, 5, 5],
        4: [4, 5, 4],
        5: [5, 4, 5],
        6: [5, 5, 4],
        7: [4, 4, 5],
        8: [4, 4, 3],
        9: [4, 5, 4],
        10: [5, 4, 5],
    }
    for movie_id, scores in ratings.items():
        for score in scores:
            db.execute("INSERT INTO ratings (movie_id, nota) VALUES (?, ?)", (movie_id, score))
        avg = sum(scores) / len(scores)
        db.execute("UPDATE movies SET nota_media = ? WHERE id = ?", (avg, movie_id))
