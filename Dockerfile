# FireGuard server: sensor and vision ONNX models, REST API and the web dashboard.
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PORT=7860
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py dashboard.html ./
COPY models_onnx ./models_onnx
RUN useradd -m app && chown -R app /app
USER app
EXPOSE 7860
# One worker: the camera loop and alert state live in memory.
CMD gunicorn server:app --bind 0.0.0.0:${PORT} --workers 1 --threads 8 --timeout 120
