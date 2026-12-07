"""${{ values.name }}: ${{ values.description }}

Sahip: ${{ values.owner }}
Kod, requirements.txt ve imaj: https://github.com/hasan-soh-sahin/${{ values.name }}

RHDH "Python Airflow Isi" sablonuyla uretildi. Is mantigi uygulama reposundadir; bu DAG o reponun
imajini airflow-jobs namespace'inde bir pod olarak calistirir. Guncel imaji her calismada Argo CD'nin
senkronladigi `${{ values.name }}-image` ConfigMap'inden okur: uygulama reposuna yapilan her push
(Tekton build -> Argo CD sync) bu DAG'e dokunmadan sonraki calismaya yansir.
"""
from datetime import datetime, timedelta

from airflow.providers.cncf.kubernetes.operators.pod import KubernetesPodOperator
from airflow.sdk import dag, task

APP = "${{ values.name }}"
NAMESPACE = "airflow-jobs"


@dag(
    dag_id=APP,
    schedule={% if values.schedule == "manual" %}None{% else %}"${{ values.schedule }}"{% endif %},
    start_date=datetime(2026, 1, 1),
    catchup=False,
    is_paused_upon_creation=False,
    tags=["python-job", "${{ values.team }}"],
    doc_md=__doc__,
)
def ${{ values.module }}():
    # Ilk imaj build edilip Argo CD senkronlayana kadar (~1-3 dk) bekleyebilsin diye retry'li
    @task(retries=5, retry_delay=timedelta(minutes=1))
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
            raise RuntimeError(f"{APP} icin imaj henuz build edilmedi (Tekton python-job-build)")
        print(f"Kullanilacak imaj: {image}")
        return image

    KubernetesPodOperator(
        task_id="calistir",
        name=APP,
        namespace=NAMESPACE,
        image=imaj_bul(),
        in_cluster=True,
        # RHDH Kubernetes sekmesi is pod'larini bu label ile bulur
        labels={"backstage.io/kubernetes-id": APP},
        env_vars={"AIRFLOW_RUN_ID": "{{ run_id }}"},
        get_logs=True,
        on_finish_action="delete_succeeded_pod",
    )


${{ values.module }}()
