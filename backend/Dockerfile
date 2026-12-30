FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY backend backend
COPY tests/test_lens.py tests/test_lens.py
COPY tests/persistence.py tests/persistence.py
ENV PYTHONPATH=/app
USER 10001
ENV LENS_DATA=/data
CMD ["python","-m","uvicorn","backend.api:app","--host","0.0.0.0","--port","8765","--no-access-log"]
