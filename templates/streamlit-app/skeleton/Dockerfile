FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
# OCP rastgele UID ile de calisir
USER 1001
EXPOSE 8501
CMD ["streamlit", "run", "app.py"]
