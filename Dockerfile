FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STUDYMATE_TRANSPORT=streamable-http \
    PORT=8000

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py .
RUN mkdir -p /data /app/course_notes
ENV STUDYMATE_DATA_DIR=/data
EXPOSE 8000
CMD ["python", "server.py"]
