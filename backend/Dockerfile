# Placeholder Dockerfile for the Plan B FastAPI backend.
# Later implementation will:
# - install the dependency manifest, including pytest and an HTTP client
# - copy application code and backend/tests/ into the image
# - run the FastAPI server as the container process
# Starting the container must not run pytest.
# This scaffold does not build a working API image.
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
# RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# EXPOSE 8000
# CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
