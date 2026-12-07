"""${{ values.name }}: ${{ values.description }} (PySpark)

Sahip: ${{ values.owner }}
Kod, requirements.txt ve imaj: https://github.com/hasan-soh-sahin/${{ values.name }}

RHDH "PySpark Airflow Isi" sablonuyla uretildi. Spark isi kendi imajinda (Python + Java + PySpark)
airflow-jobs namespace'inde tek pod olarak, local[*] modunda calisir. Guncel imaj her calismada Argo CD'nin
senkronladigi `${{ values.name }}-image` ConfigMap'inden okunur.
"""
from datetime import datetime, timedelta

from airflow.providers.cncf.kubernetes.operators.pod import KubernetesPodOperator
from airflow.sdk import dag, task
from kubernetes.client import models as k8s

APP = "${{ values.name }}"
NAMESPACE = "airflow-jobs"


@dag(
    dag_id=APP,
    schedule={% if values.schedule == "manual" %}None{% else %}"${{ values.schedule }}"{% endif %},
    start_date=datetime(2026, 1, 1),
    catchup=False,
    is_paused_upon_creation=False,
    tags=["spark-job", "${{ values.team }}"],
    doc_md=__doc__,
)
def ${{ values.module }}():
    # Ilk imaj build edilip Argo CD senkronlayana kadar (~3-5 dk, Spark imaji buyuk) bekleyebilsin
    @task(retries=8, retry_delay=timedelta(minutes=1))
    def imaj_bul() -> str:
        """Argo CD'nin senkronladigi <APP>-image ConfigMap'inden guncel imaji okur."""
        from kubernetes import client, config
        from kubernetes.client.exceptions import ApiException

        config.load_incluster_config()
        try:
            cm = client.CoreV1Api().read_namespaced_config_map(f"{APP}-image", NAMESPACE)
        except ApiException as e:
            if e.status == 404:
                raise RuntimeError(
                    f"{NAMESPACE}/{APP}-image yok: Argo CD henuz senkronlamadi (ci-poller ~1 dk)"
                ) from e
            raise
        image = (cm.data or {}).get("image", "")
        if not image or image.endswith(":pending"):
            raise RuntimeError(f"{APP} icin imaj henuz build edilmedi (Tekton spark-job-build)")
        print(f"Kullanilacak imaj: {image}")
        return image

    KubernetesPodOperator(
        task_id="spark_calistir",
        name=APP,
        namespace=NAMESPACE,
        image=imaj_bul(),
        in_cluster=True,
        labels={"backstage.io/kubernetes-id": APP},
        env_vars={
            "AIRFLOW_RUN_ID": "{{ run_id }}",
            "SPARK_MASTER": "local[2]",  # driver JVM heap varsayilan 1g, pod limiti 2Gi
        },
        # Spark JVM'i icin: demo kotasi airflow-jobs'ta toplam 4Gi limit
        container_resources=k8s.V1ResourceRequirements(
            requests={"cpu": "500m", "memory": "1Gi"},
            limits={"memory": "2Gi"},
        ),
        get_logs=True,
        on_finish_action="delete_succeeded_pod",
        startup_timeout_seconds=600,  # buyuk imajin ilk cekilmesi
    )


${{ values.module }}()
