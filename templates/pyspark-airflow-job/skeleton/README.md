# ${{ values.name }}

${{ values.description }}

Airflow'da zamanlanmis calisan bir **PySpark** isi. Bu repo isin **kodunu ve imajini** tutar
(Python 3.12 + Java 21 + PySpark); isi zamanlayan DAG ortak repodadir:
`airflow-demo-dags/dags/${{ values.dagFile }}`.

Spark, pod icinde `local[*]` modunda calisir (ayri driver/executor pod'u yok). Kucuk/orta veri ve demo icin
uygundur; buyuk veri icin Spark Operator (ayri executor pod'lari) gerekir - platform ekibiyle konusun.

## Nasil calisir

```
git push (bu repo)
  -> ci-poller (~1 dk) -> Tekton spark-job-build: imaj build -> pytest (imajin icinde) -> deploy/k3d/job-image.yaml'a etiket
  -> Argo CD: airflow-jobs/${{ values.name }}-image ConfigMap'ini senkronlar
  -> Airflow DAG'i sonraki calismada yeni imaji kullanir (pod: airflow-jobs, 1-2 Gi bellek)
```

## Gelistirme

Lokalde Java 17 veya 21 gerekir (`brew install openjdk@21`) - ya da dogrudan imajla calisin:

```bash
git clone https://github.com/hasan-soh-sahin/${{ values.name }}.git && cd ${{ values.name }}

# A) Docker ile (Java kurmadan, pipeline'la ayni ortam)
docker build -t ${{ values.name }} .
docker run --rm ${{ values.name }}                          # isi calistir
docker run --rm ${{ values.name }} python -m pytest tests   # Tekton'un calistirdigi testler

# B) Lokal Python + Java 21
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python main.py && python -m pytest tests

git add -A && git commit -m "..." && git push
```

- **Kod:** `main.py` -> `extract()` (okuma), `transform()` (Spark islemleri). Baska modul ekleyebilirsiniz.
- **Kutuphane:** `requirements.txt`'e surumuyle ekleyin. PySpark surumunu Java 21 ile uyumlu tutun (Spark 4.x).
- **Kaynak/siklik:** ortak repodaki DAG dosyasi (`SPARK_MASTER`, `-Xmx`, pod bellek limiti, schedule).
- `deploy/k3d/job-image.yaml`'a elle dokunmayin; Tekton gunceller.

## Nereden izlenir

| Ne | Nerede |
|---|---|
| Build / test | RHDH -> bu bilesen -> CI sekmesi, ya da http://tekton.localhost:8080 |
| Imaj senkronu | RHDH -> Argo CD sekmesi, ya da http://argocd.localhost:8080 |
| Calismalar ve Spark loglari | http://airflow.localhost:8080/dags/${{ values.name }} |
| Spark pod'lari | RHDH -> Kubernetes sekmesi |
