FROM python:3.10-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
HOME=/tmp \
SPARK_LOCAL_HOSTNAME=127.0.0.1 \
SPARK_SUBMIT_OPTS="-Duser.home=/tmp -Divy.home=/tmp/.ivy2" \
PYSPARK_SUBMIT_ARGS="--conf spark.jars.ivy=/tmp/.ivy2 pyspark-shell"

RUN apt-get update && apt-get install -y --no-install-recommends procps && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x /app/run.sh
