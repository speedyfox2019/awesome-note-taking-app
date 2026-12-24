FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONPATH=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# API server. Starting the container does not run pytest.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
