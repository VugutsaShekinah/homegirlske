#!/usr/bin/env bash
# Render build script. Runs on every deploy.
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
