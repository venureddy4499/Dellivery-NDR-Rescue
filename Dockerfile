FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY *.py *.html ./
ENV DATA_DIR=/data
EXPOSE 8000
CMD ["sh","-c","exec python -m uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-access-log"]
