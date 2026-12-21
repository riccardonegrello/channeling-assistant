FROM python:3.14-slim

# Copia il binario di uv dall'immagine ufficiale di Astral
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Cartella di lavoro dentro il container
WORKDIR /app

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen  --no-install-project --no-cache

# Copia il codice del progetto
COPY . .
# folder necessari per main.py
RUN mkdir -p papers data

# Mette nel PATH l'ambiente virtuale creato da uv
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

# Avvia uvicorn su 0.0.0.0 per accettare connessioni dall'esterno del container
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]