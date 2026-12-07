"""${{ values.name }}: ${{ values.description }}

Airflow bu dosyayi isin kendi imajinda (Dockerfile: Python + Java + PySpark) bir pod olarak calistirir:
`python main.py`. Spark, pod icinde local[*] modunda calisir (driver + executor ayni JVM'de).
Is mantigini transform() icine yazin; kutuphaneleri requirements.txt'e ekleyin.
"""
import logging
import os

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

log = logging.getLogger("${{ values.name }}")


def spark_session() -> SparkSession:
    return (
        SparkSession.builder.appName("${{ values.name }}")
        .master(os.environ.get("SPARK_MASTER", "local[*]"))
        .config("spark.ui.enabled", "false")
        .config("spark.ui.showConsoleProgress", "false")  # Airflow loguna ilerleme cubugu basmasin
        .config("spark.sql.shuffle.partitions", os.environ.get("SPARK_SHUFFLE_PARTITIONS", "4"))
        .getOrCreate()
    )


def extract(spark: SparkSession) -> DataFrame:
    """Ornek veri. Gercek iste burada dosya/veritabani okunur (spark.read...)."""
    satirlar = [
        ("Marmara", "2026-12-01", 120.5), ("Ege", "2026-12-01", 80.0),
        ("Marmara", "2026-12-02", 99.9), ("Akdeniz", "2026-12-02", 45.25),
        ("Ege", "2026-12-03", 60.0), ("Marmara", "2026-12-03", 10.0),
    ]
    return spark.createDataFrame(satirlar, ["bolge", "tarih", "tutar"])


def transform(df: DataFrame) -> DataFrame:
    """Isin kendisi: bolge bazinda toplam ve islem sayisi."""
    return (
        df.groupBy("bolge")
        .agg(F.round(F.sum("tutar"), 2).alias("toplam"), F.count("*").alias("adet"))
        .orderBy(F.desc("toplam"))
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    log.info("Basladi (run_id=%s)", os.environ.get("AIRFLOW_RUN_ID", "lokal"))
    spark = spark_session()
    spark.sparkContext.setLogLevel("WARN")
    try:
        sonuc = transform(extract(spark))
        for satir in sonuc.collect():
            log.info("%s", satir.asDict())
        log.info("Bitti: %d satir (Spark %s)", sonuc.count(), spark.version)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
