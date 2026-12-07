"""${{ values.name }}: ${{ values.description }}

Airflow bu dosyayi isin kendi imajinda (Dockerfile) bir pod olarak calistirir:
`python main.py`. Is mantigini run() icine yazin; kutuphaneleri requirements.txt'e ekleyin.
"""
import logging
import os
import platform

log = logging.getLogger("${{ values.name }}")


def run() -> dict:
    """Isin kendisi. Donen ozet loga yazilir (Airflow task logunda gorunur)."""
    return {
        "uygulama": "${{ values.name }}",
        "airflow_run_id": os.environ.get("AIRFLOW_RUN_ID", "lokal"),
        "python": platform.python_version(),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    log.info("Basladi")
    sonuc = run()
    log.info("Bitti: %s", sonuc)


if __name__ == "__main__":
    main()
