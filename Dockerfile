FROM python:3.14-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    DJANGO_SETTINGS_MODULE=detectUI.settings.production \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0t64 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache

COPY detectUI/ ./detectUI/
RUN mkdir -p detectUI/media detectUI/staticfiles model_weights \
    && chown -R app:app detectUI/media detectUI/staticfiles

USER app
EXPOSE 8000
CMD ["/bin/sh", "-ec", "python detectUI/manage.py migrate --noinput && python detectUI/manage.py collectstatic --noinput && exec gunicorn --chdir detectUI --bind 0.0.0.0:8000 --workers 1 --timeout 120 detectUI.wsgi:application"]
