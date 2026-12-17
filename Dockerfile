FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY schema.sql db.py app.py site_import.py logins.txt ./

# БД создаётся/обновляется при старте (entrypoint), а не на build — чтобы жила на volume
ENTRYPOINT ["sh", "-c", "python3 db.py && python3 -m streamlit run app.py --server.headless true --server.port 8501 --server.address 0.0.0.0"]

EXPOSE 8501