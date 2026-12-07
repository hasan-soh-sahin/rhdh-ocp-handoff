# rhdh-ocp-handoff

Red Hat Developer Hub (RHDH) sablonlarini ve Tekton / Argo CD / Kubernetes / Airflow gorunurlugunu
lokal bir k3d demosundan OpenShift (OCP) + GitLab + Harbor + RHDH Operator ortamina tasimak icin
gereken dosyalar. Demo ortaminda uctan uca dogrulandi.

| Yol | Icerik |
|---|---|
| `docs/kurum-uyarlama.md` | **Buradan basla.** Esleme, gorunurluk kurallari, CI/CD, RBAC, sablon cevirme listesi, claude.ai baslangic metni |
| `scripts/ocp-discovery.sh` | OCP'de salt-okunur durum raporu (secret degeri okumaz, token alanlarini maskeler) |
| `templates/` | RHDH sablonlari: `python-airflow-job`, `pyspark-airflow-job`, `streamlit-app` (GitHub/k3d surumu) |
| `reference/` | Demo ayarlari: RHDH helm values, Tekton pipeline/task'lari, Argo CD values, RBAC ornekleri |

Hizli baslangic (OCP'de, `oc login` sonrasi):
```bash
git clone https://github.com/hasan-soh-sahin/rhdh-ocp-handoff.git && cd rhdh-ocp-handoff
MASK_DOMAIN=<kurum-domain> bash scripts/ocp-discovery.sh > ocp-durum.txt 2>&1
```
Sonra `docs/kurum-uyarlama.md` + `ocp-durum.txt`'yi claude.ai'ye ver (bolum 9'daki metinle).

Not: Kurum host adlari ve secret'lar bu repoda yoktur; `<GITLAB>`, `<HARBOR>`, `harbor.example.com/proje` gibi
yer tutucular kurumda doldurulur. Demo parolalari/hash'leri cikarildi.
