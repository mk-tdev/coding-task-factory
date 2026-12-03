FROM python:3.12-slim
WORKDIR /app
COPY gate.py wake.html ./
ENV PYTHONUNBUFFERED=1
CMD ["python", "gate.py"]
