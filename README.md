# FISIOEMA

Aplicación web de gestión para un consultorio de fisioterapia (Django).

## Puesta en marcha

```bash
python -m venv .venv
source .venv/bin/activate
pip install django reportlab
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
