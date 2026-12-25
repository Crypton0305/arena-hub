#!/bin/bash
set -e

echo "=== ArenaHub Build Script ==="

# Install Python dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --no-input

# Run migrations
echo "Running migrations..."
python manage.py migrate --run-syncdb

echo "=== Build complete ==="
