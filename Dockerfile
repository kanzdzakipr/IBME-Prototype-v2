FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gosu \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x docker-entrypoint.sh

RUN useradd -m appuser && chown -R appuser:appuser /app

EXPOSE 5000

# Container start sebagai root supaya entrypoint bisa chown volume yang di-mount dari
# host, lalu drop ke appuser (gosu) sebelum benar-benar menjalankan gunicorn.
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "--timeout", "120", "app:app"]
