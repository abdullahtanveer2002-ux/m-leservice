FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY api.py alarmregel.py database.py ./
USER 65534:65534
CMD ["python", "-B", "api.py"]
