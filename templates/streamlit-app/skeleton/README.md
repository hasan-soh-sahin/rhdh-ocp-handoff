# ${{ values.name }}

${{ values.description }}

Streamlit web uygulamasi: http://${{ values.name }}.localhost:8080

## Nasil calisir

```
git push (bu repo)
  -> ci-poller (~1 dk) -> Tekton streamlit-build-deploy: imaj build -> deploy/overlays/k3d'ye yeni etiket (tekton-ci)
  -> Argo CD: streamlit-apps namespace'ine Deployment/Service/Ingress uygular -> rollout
```

Cluster'a elle `kubectl apply/scale` yapmayin: Argo CD selfHeal geri alir. Degisiklikleri bu repodan yapin.

## Gelistirme

```bash
git clone https://github.com/hasan-soh-sahin/${{ values.name }}.git && cd ${{ values.name }}
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py          # http://localhost:8501
```

## Dosyalar

| Dosya | Icerik |
|---|---|
| `app.py` | Uygulama |
| `requirements.txt` | Bagimliliklar (imaja kurulur) |
| `Dockerfile` | Imaj |
| `deploy/base` | Deployment + Service |
| `deploy/overlays/k3d` | k3d: lokal registry + Traefik Ingress (imaj etiketini Tekton yazar) |
| `deploy/overlays/ocp` | Kurum (OCP Route) karsiligi, referans |
