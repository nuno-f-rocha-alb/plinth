FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY run.py ./

# Built SPA copied in by compose mount or a frontend-build stage; placeholder dir keeps Flask happy.
RUN mkdir -p /data/storage

EXPOSE 5001
CMD ["python", "run.py"]
