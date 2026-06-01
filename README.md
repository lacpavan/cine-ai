# CineAI

CineAI é uma aplicação web acadêmica inspirada visualmente no Letterboxd para cadastro, avaliação, favoritos, busca e recomendação inteligente de filmes.

## Tecnologias

- Python
- Flask
- SQLite
- Pandas
- Scikit-learn
- HTML5
- CSS3
- JavaScript

## Funcionalidades

- CRUD completo de filmes
- Avaliações de 1 a 5 estrelas com média automática
- Favoritos com pagina dedicada
- Busca por título, gênero, descrição e palavras-chave
- Catálogo importado de `movies_metadata.csv.zip` com títulos, gêneros, sinopses, notas e pôsteres
- Feed responsivo em grid com cards de posters
- Recomendações por Inteligência Artificial usando `TfidfVectorizer` e `cosine_similarity`
- Filmes mockados inseridos automaticamente no primeiro uso
- Filtros, paginacao, animacoes e estados de loading

## Estrutura

```text
CineAI/
  app.py
  database/
    db.py
  models/
    movie.py
    recommender.py
  routes/
    movie_routes.py
  templates/
  static/
    css/
    js/
    images/
  requirements.txt
```

## Como executar

> Observação: o CineAI completo é uma aplicação Flask. Para deploy com CRUD, login, SQLite e recomendações, use uma hospedagem que execute Python/Flask. O arquivo `index.html` na raiz existe apenas para evitar erro de homepage em plataformas de upload estático.

1. Crie e ative um ambiente virtual:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Instale as dependências:

```bash
pip install -r requirements.txt
```

3. Rode a aplicação:

```bash
python app.py
```

4. Acesse no navegador:

```text
http://127.0.0.1:5000
```

## Deploy no Render

1. Suba este projeto para um repositório no GitHub.
2. No Render, clique em **New +** e escolha **Web Service**.
3. Conecte o repositório do CineAI.
4. Configure:

```text
Environment: Python
Build Command: pip install -r requirements.txt
Start Command: gunicorn app:app
```

5. Em **Environment Variables**, adicione:

```text
SECRET_KEY = qualquer texto secreto grande
DATABASE_PATH = database/cineai.sqlite3
```

6. Clique em **Deploy Web Service**.

O projeto também inclui `Procfile` e `render.yaml`, então o Render pode detectar parte da configuração automaticamente.

Observação: no plano gratuito, o SQLite fica no sistema de arquivos do serviço. Para uso acadêmico e demonstração funciona bem; para produção real, o ideal é migrar para PostgreSQL.

## Login administrativo

Use o login para cadastrar, editar e excluir filmes. Também é possível criar novos usuários pela página `/cadastro`.

- Usuário: `admin`
- E-mail alternativo: `admin@cineai.com`
- Senha: `cineai123`

Por segurança, o usuário só consegue excluir filmes cadastrados por ele mesmo. Filmes importados da base pública não exibem botão de exclusão no catálogo.

## Banco de dados

O SQLite fica em `database/cineai.sqlite3` e é criado automaticamente na primeira execução com as tabelas:

- `movies`
- `ratings`
- `favorites`
## Importação Movies Metadata

O projeto inclui o importador `database/import_metadata.py`, que lê o arquivo `movies_metadata.csv.zip`, valida quais pôsteres realmente carregam, remove os filmes antigos e grava o novo catálogo no SQLite.

Para importar novamente:

```bash
python -c "from app import app; from database.import_metadata import replace_movies_from_metadata; ctx = app.app_context(); ctx.push(); print(replace_movies_from_metadata())"
```

## Algoritmo de recomendação

O recomendador combina `descricao`, `genero` e `palavras_chave` de cada filme em um corpus textual. Em seguida:

1. Vetoriza os textos com `TfidfVectorizer`.
2. Calcula similaridade entre os vetores com `cosine_similarity`.
3. Ordena os filmes mais próximos do filme escolhido.
4. Exibe os 5 filmes mais similares.

Esse fluxo demonstra processamento de texto, aprendizado de máquina aplicado à recomendação e integração com uma aplicação web Flask.

## Projeto desenvolvido por alunos do curso de Inteligência Artificial da USCS.

| Nome | GitHub |
|------|--------|
| Larissa Pavan | [@lacpavan](https://github.com/lacpavan) |
| Beatriz Mayumi | [@BiaMayumi](https://github.com/BiaMayumi) |
| Thiago Alves Serra | [@thiagoexpressoDev](https://github.com/thiagoexpressoDev) |
| Guilherme Carvalho | [@guilhermecarvalho173](https://github.com/guilhermecarvalho173) |
| Samuel de Castro | — |
| Luana Goto | — |
| Maria Clara Esteves | [@uusaagii](https://github.com/uusaagii) |
