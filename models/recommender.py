import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from database.db import get_db


class MovieRecommender:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words=None, lowercase=True)

    def recommend(self, movie_id, limit=5):
        rows = get_db().execute("SELECT * FROM movies ORDER BY id").fetchall()
        if len(rows) < 2:
            return []

        df = pd.DataFrame([dict(row) for row in rows])
        if movie_id not in df["id"].values:
            return []

        df["conteudo"] = (
            df["descricao"].fillna("")
            + " "
            + df["genero"].fillna("")
            + " "
            + df["palavras_chave"].fillna("")
            + " "
            + df.get("diretor", pd.Series("", index=df.index)).fillna("")
            + " "
            + df.get("elenco", pd.Series("", index=df.index)).fillna("")
        )

        matrix = self.vectorizer.fit_transform(df["conteudo"])
        movie_index = df.index[df["id"] == movie_id][0]
        similarity = cosine_similarity(matrix[movie_index], matrix).flatten()

        scores = list(enumerate(similarity))
        scores = sorted(scores, key=lambda item: item[1], reverse=True)
        similar_items = [(index, score) for index, score in scores if index != movie_index][:limit]
        recommendations = []
        for index, score in similar_items:
            item = df.iloc[index].to_dict()
            item["similarity_score"] = round(float(score) * 100, 1)
            recommendations.append(item)
        return recommendations
