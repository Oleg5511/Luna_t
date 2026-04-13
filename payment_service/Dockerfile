FROM python:3.10

WORKDIR /opt/payment_service

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

COPY requirements.txt requirements.txt

RUN  apt-get update  \
     && apt-get install -y netcat-traditional \
     && apt-get install -y postgresql-client\
     && pip install --no-cache-dir --upgrade pip \
     && pip install --no-cache-dir -r requirements.txt

COPY . .
EXPOSE 8000
