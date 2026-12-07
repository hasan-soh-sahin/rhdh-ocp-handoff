# ${{ values.name }}

${{ values.description }}

Airflow'da zamanlanmis calisan bir Python isi. Bu repo isin **kodunu ve imajini** tutar;
isi zamanlayan DAG ortak repodadir: `airflow-demo-dags/dags/${{ values.dagFile }}`.

## Nasil calisir

```
git push (bu repo)
  -> ci-poller (~1 dk) -> Tekton python-job-build: pytest -> imaj build -> deploy/k3d/job-image.yaml'a yeni etiket
  -> Argo CD: airflow-jobs/${{ values.name }}-image ConfigMap'ini senkronlar
  -> Airflow DAG'i sonraki calismada yeni imaji kullanir (pod: airflow-jobs namespace'i)
```

## Gelistirme

```bash
git clone https://github.com/hasan-soh-sahin/${{ values.name }}.git && cd ${{ values.name }}
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt pytest

python main.py                 # isi lokalde calistir
python -m pytest tests         # Tekton'un calistirdigi testler

git add -A && git commit -m "..." && git push
```

- **Kod:** `main.py` icindeki `run()` fonksiyonu. Baska modul/dosya ekleyebilirsiniz; imaja hepsi kopyalanir.
- **Kutuphane:** `requirements.txt`'e surumuyle ekleyin (`pandas==2.2.3`). Sadece bu isin imajina kurulur.
- **Siklik / DAG ayari:** ortak repodaki DAG dosyasini degistirin (`airflow-demo-dags`).
- `deploy/k3d/job-image.yaml`'a elle dokunmayin; Tekton gunceller.

## Nereden izlenir

| Ne | Nerede |
|---|---|
| Build / test | RHDH -> bu bilesen -> CI sekmesi, ya da http://tekton.localhost:8080 |
| Imaj senkronu | RHDH -> Argo CD sekmesi, ya da http://argocd.localhost:8080 |
| Calismalar ve loglar | http://airflow.localhost:8080/dags/${{ values.name }} |
| Is pod'lari | RHDH -> Kubernetes sekmesi |
