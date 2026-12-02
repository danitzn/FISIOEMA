# FISIOEMA

Aplicación web de gestión para un consultorio de fisioterapia (Django).

## Desarrollo

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver        # usa FISIOEMA.settings.dev
python manage.py test fisio
```

## Producción

Copie `.env.example` a `.env` (o use variables de entorno reales) y defina como mínimo
`DJANGO_SECRET_KEY` y `DJANGO_ALLOWED_HOSTS`. `wsgi.py`/`asgi.py` usan `FISIOEMA.settings.prod`,
que no arranca si falta alguno de los dos.

```bash
python manage.py collectstatic
python manage.py check --deploy
```

Los archivos estáticos (`staticfiles/`) debe servirlos el servidor web.

## Estructura

- `FISIOEMA/settings/` — `base.py` (común), `dev.py`, `prod.py`.
- `fisio/models/`, `fisio/views/` — agrupados por dominio (personas, catálogo, agenda, clínica, caja, reportes).
- `fisio/urls.py` — rutas de la app; `fisio/templates/partials/` — menús por rol y parciales.
- `fisio/static/vendor/` — Bootstrap y FullCalendar servidos localmente (sin CDN).
