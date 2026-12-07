FROM python:3.12-slim

# PySpark bir JVM ister: Debian 13 (trixie) Java 21 (Spark 4.x destekler)
RUN apt-get update \
 && apt-get install -y --no-install-recommends openjdk-21-jre-headless procps \
 && rm -rf /var/lib/apt/lists/* \
 # Hadoop/Spark kullanici adini /etc/passwd'den okur; kaydi olmayan uid ile
 # "LoginException: invalid null input: name" verir
 && useradd --uid 1001 --create-home --shell /usr/sbin/nologin spark

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Mimariden bagimsiz JAVA_HOME (arm64/amd64)
RUN ln -s "$(dirname "$(dirname "$(readlink -f "$(which java)")")")" /opt/java
ENV JAVA_HOME=/opt/java

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

USER 1001
CMD ["python", "main.py"]
