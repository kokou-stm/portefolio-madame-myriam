FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
COPY deploy/cloudrun/requirements.txt requirements-cloudrun.txt
RUN pip install -r requirements.txt -r requirements-cloudrun.txt

COPY . .

RUN DJANGO_SECRET_KEY=build-only DJANGO_DEBUG=0 \
    python manage.py collectstatic --noinput

EXPOSE 8080

CMD ["deploy/cloudrun/start.sh"]
