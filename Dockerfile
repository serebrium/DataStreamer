FROM python:3.11-slim
ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*
COPY . /app
RUN python -m pip install -U pip \
 && pip install streamlit pandas plotly reportlab psycopg2-binary
EXPOSE 5000
CMD ["streamlit","run","app.py","--server.port","5000","--server.address","0.0.0.0"]
