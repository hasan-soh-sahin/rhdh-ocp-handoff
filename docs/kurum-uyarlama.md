# Kuruma uyarlama: k3d demo -> OCP + GitLab + Harbor + RHDH Operator

Bu belge, bu demoda (k3d + GitHub) dogrulanan RHDH sablonlarini ve gorunurlugu (Tekton, Argo CD,
Kubernetes, Airflow linkleri) kurumdaki OCP ortamina tasimak icindir. Is bilgisayarinda Claude Code
yok ve GitHub girisi kapali; akis **claude.ai sohbeti + bu public repo (girissiz okunur) + `oc`** uzerinden yurur.

> Kurum bilgisi (host adlari, Harbor/GitLab adresleri, secret'lar) bu repoya ve GitHub'a **yazilmaz**.
> Asagida `<GITLAB>`, `<HARBOR>`, `<APPS_DOMAIN>` gibi yer tutucular var; kurumda doldurulur.

## 0. Is bilgisayarinda calisma sekli

1. OCP'ye `oc login` ol, durum raporunu al (salt-okunur, secret degeri okumaz, ayrinti dosyanin basinda):
   ```bash
   # git clone https://github.com/hasan-soh-sahin/rhdh-ocp-handoff.git   (giris gerekmez)
   # ya da GitHub'da scripts/ocp-discovery.sh -> "Raw" -> kaydet / kopyala-yapistir
   MASK_DOMAIN=<kurum-domain> bash ocp-discovery.sh > ocp-durum.txt 2>&1
   ```
   `ocp-durum.txt`'yi **paylasmadan once oku**; kurum politikasina gore gereken yeri maskele.
2. claude.ai'de yeni sohbet ac. Bu belgeyi (tamamini) + `ocp-durum.txt`'yi yapistir, sonra bolum 9'daki
   baslangic metnini gonder.
3. Sablon dosyalarina ihtiyac olunca GitHub'dan ilgili dosyayi ac, sohbete yapistir
   (`templates/<sablon>/...`; Tekton/RHDH ornekleri `reference/`). Claude kurum surumunu uretir, sen GitLab'a commit'lersin.
4. Kurumdaki ilerlemeyi bu belgeye degil, kurumdaki repoya (GitLab) yaz.

## 1. Hedef

Demodaki uc sablon turunun kurum karsiligi, iki RHDH grubunun kullanabilecegi sekilde:

| Sablon (demo) | Uretilen | Calistigi yer |
|---|---|---|
| `python-airflow-job` "Python Airflow Isi" | is reposu + ortak DAG reposuna PR | Airflow (KubernetesPodOperator, is kendi imajinda) |
| `pyspark-airflow-job` "PySpark Airflow Isi" | ayni, imajda JVM + pyspark | Airflow, `local[N]` Spark |
| `streamlit-app` "Python Streamlit Uygulamasi" | uygulama reposu | Deployment + Service + Route |

Her bilesenin RHDH sayfasinda: **Kubernetes** (pod'lar), **CI** (Tekton run'lari), **CD** (Argo CD sync/health),
**linkler** (Airflow DAG, uygulama URL'i, repo). Sahip = iki gruptan biri.

## 2. Mimari esleme

| Demo (k3d) | Kurum (OCP) | Not |
|---|---|---|
| GitHub, `publish:github` | GitLab, `publish:gitlab` (+ `publish:gitlab:merge-request` DAG PR'i icin) | RHDH'de `integrations.gitlab` tanimli olmali; scaffolder gitlab modulu dynamic plugin |
| ci-poller (dakikada bir yoklama) | **GitLab webhook** | Yoklama GEREKSIZ. Iki secenek asagida (bolum 4) |
| Repo topic'i (`k3d-job`, `k3d-spark`, `k3d-app`) | GitLab topic veya grup/alt-grup | Argo CD ApplicationSet SCM provider GitLab **gruplarini** destekler (demodaki "GitHub User hesabi" sorunu yok) |
| k3d registry, kaniko | Harbor (`<HARBOR>/<proje>/<ad>`), kaniko veya `buildah` ClusterTask/resolver | Pull icin namespace'te Harbor robot pull secret'i |
| Traefik Ingress `<ad>.localhost` | OCP Route (`overlays/ocp/route.yaml` zaten var) | Host verilmezse `<ad>-<ns>.<APPS_DOMAIN>` |
| Argo CD (helm) + ci-poller'in actigi Application | OpenShift GitOps; Application'i ApplicationSet uretir | Hedef namespace'te `argocd.argoproj.io/managed-by=<argocd-ns>` label'i gerekir |
| RHDH helm chart | RHDH Operator (`Backstage` CR) | Ayarlar: `spec.application.appConfig.configMaps`, `dynamicPluginsConfigMapName`, `extraEnvs.secrets` |
| guest girisi | OIDC (Keycloak / AD) + RBAC plugin'i | Iki grup ve uyeleri zaten var |
| Airflow helm (LocalExecutor, git-sync) | Kurumdaki Airflow (varsa) | Rapor `5. Airflow` bolumu: surum, executor, git-sync, Route |

## 3. Gorunurluk kurallari (demoda dogrulandi, aynen gecerli)

`catalog-info.yaml` (sablon iskeletinde):
```yaml
metadata:
  annotations:
    gitlab.com/project-slug: <grup>/<ad>            # demoda github.com/project-slug
    backstage.io/kubernetes-id: <ad>                # Kubernetes + Tekton sekmesi
    tekton.dev/cicd: "true"                         # Tekton sekmesi
    argocd/app-name: <ad>                           # Argo CD sekmesi (veya argocd/app-selector)
  links:
    - { url: https://<airflow-route>/dags/<ad>, title: Airflow DAG, icon: dashboard }
    - { url: https://<ad>-<ns>.<APPS_DOMAIN>, title: Uygulama }   # Streamlit
spec:
  owner: group:default/<grup>                        # OwnerPicker'dan gelir
```
- **Cluster kaynaklari** (Deployment, Pod, ConfigMap) `backstage.io/kubernetes-id: <ad>` **label**'i tasimali
  (kustomize `labels: includeTemplates: true`, demodaki `deploy/base/kustomization.yaml`).
- **PipelineRun'lar** da ayni label'i tasimali; yoksa Tekton sekmesi bos kalir (demoda en cok unutulan sey).
  Pipelines-as-Code'da `.tekton/*.yaml` PipelineRun `metadata.labels`'ina yazilir; Triggers'ta TriggerTemplate'e.
- Tekton sekmesi veriyi **kubernetes-backend** uzerinden okur: `kubernetes.customResources`'ta
  `tekton.dev/v1 pipelineruns, taskruns` olmali ve RHDH'nin cluster SA'si bunlari okuyabilmeli.
- Argo CD plugin'i: Argo CD'ye **salt-okunur** bir hesap/token ile baglan (`accounts.rhdh: apiKey` + `role:readonly`);
  admin token'i kullanma. Ayni token `id`'si ile ikinci token 500 verir -> id'ye zaman damgasi ekle.
- Airflow'un RHDH plugin'i yok; gorunurluk = **link** (catalog `links`) + Kubernetes sekmesinde is pod'lari
  (is pod'larina da `backstage.io/kubernetes-id` label'i: demodaki DAG `KubernetesPodOperator(labels=...)`).

## 4. CI tetikleme (kurumda webhook calisir)

**A) Pipelines-as-Code (onerilen, OpenShift Pipelines'ta yerlesik):**
- Her uygulama reposunda `.tekton/push.yaml` (sablon iskeletine eklenir) + cluster'da `Repository` CR
  (repo URL'i + GitLab token secret'i). PaC GitLab webhook'unu alir, PipelineRun'i repodan okur.
- Sablon `Repository` CR'ini nasil olusturur: (a) platform ekibinin GitOps reposuna MR (`publish:gitlab:merge-request`),
  ya da (b) ApplicationSet ile, ya da (c) GitLab grup seviyesinde tek bir PaC ayari - rapordaki yetkilere gore secilir.
- PipelineRun sablonunda `labels: { backstage.io/kubernetes-id: "{{ repo_name }}" }`.

**B) Tekton Triggers:** `EventListener` + GitLab interceptor + `TriggerBinding/TriggerTemplate`; EventListener'a Route,
GitLab'da grup webhook'u. Ortak pipeline'lar (`python-job-build` vb.) demodakiyle ayni kalir.

Rapor `3. Tekton` bolumu: hangisi zaten kuruluysa (EventListener var mi, PaC `Repository` var mi) onu kullan.

**Dongu kurali (her iki secenekte):** pipeline imaj etiketini Git'e commit'ler; bu commit yeni build tetiklememeli.
Demoda yazar `tekton-ci` ile atlaniyordu. PaC: `on-cel-expression` ile `deploy/**` disindaki degisiklikler;
Triggers: CEL filtresi (`body.user_username != 'tekton-ci'` veya degisen dosyalar).

## 5. CD (Argo CD)

- GitOps kurali: cluster'a **yalniz Argo CD** uygular; Tekton `oc apply` yapmaz (selfHeal geri alir).
  Tekton sadece imaj etiketini repoya yazar + Application'a `argocd.argoproj.io/refresh=normal` anotasyonu koyar
  (60 sn yoklamayi beklememek icin; Tekton SA'sina argocd ns'de `applications get/patch`).
- Application uretimi: **ApplicationSet + SCM provider (GitLab grubu)**, filtre: topic veya `deploy/overlays/ocp`
  yolunun varligi. Demoda bu GitHub User hesabinda calismadigi icin ci-poller yazmistik; GitLab grubunda calisir.
- Python/PySpark isleri: Argo CD sadece `<ad>-image` ConfigMap'ini (is imaji) senkronlar; DAG calisirken okur.
- OpenShift GitOps namespace-scoped ise hedef namespace'ler `argocd.argoproj.io/managed-by` label'i ister.

## 6. RHDH Operator ayarlari (demodan tasinacak parcalar)

Demo dosyasi: `reference/k8s/rhdh-values.yaml` (helm). Operator'de ayni icerik ConfigMap'lere bolunur:
- `app-config` ConfigMap: `integrations.gitlab`, `catalog.locations` (sablon reposu), `kubernetes`, `argocd`,
  `app.extensions` / `homepage` (sadelestirme), `permission` + `rbac`.
- `dynamic-plugins` ConfigMap: scaffolder gitlab modulu, kubernetes(-backend), tekton, argocd(-backend), rbac.
- Secret (`extraEnvs.secrets`): `GITLAB_TOKEN`, `ARGOCD_AUTH_TOKEN`, `K8S_SA_TOKEN`, OIDC client bilgileri.

Demoda ogrenilen ve kurumda da gecerli olanlar:
- **RHDH surumune dikkat** (rapor: RHDH imaj surumu). 2.x yeni frontend sistemi: Tekton sekmesi icin eski
  `mountPoints: entity.page.ci` calismaz, plugin sekmeyi kendi ekler; 1.x'te mountPoint gerekir. Plugin paket adi/surumu
  RHDH surumune gore secilir (2.x'te Tekton/Argo CD community: `ghcr.io/redhat-developer/rhdh-plugin-export-overlays/...:bs_<backstage>__<surum>`;
  kurum ghcr'a cikamiyorsa Harbor'a mirror). Tekton ve Argo CD zaten kurulu -> once mevcut ayari raporda gor.
- `extraEnvVars`/`extraEnvs` listesi varsayilani **ezer**; mevcut girdileri koru.
- Kubernetes plugin'i cluster config'teki `skipTLSVerify`/`caData`'yi uygulamayabiliyor (`self-signed certificate in
  certificate chain`) -> `NODE_EXTRA_CA_CERTS=<CA dosyasi>`; kurumda iç CA icin muhtemelen gerekli.
- Argo CD backend API yolu `/api/backstage-community-argocd/...` (2.x); test: `.../find/name/<app>`.
- `app.extensions` dizisi dynamic-plugin varsayilanlarini ezer: varsayilandaki girdileri listeye kopyala.
  Kapatilan arayuz parcalari (2.x): `page:app/learning-paths`, `app-drawer-content:quickstart/quickstart`,
  `gh-menu-item:quickstart/quickstart`, `app-root-element:app/quickstart-init`; ana sayfa: `homepage.defaultWidgets`.
- Ilk acilis plugin indirdigi icin uzun surer; "Progress deadline exceeded" sonradan duzelebilir.

## 7. Gruplar ve yetki (iki grup)

- Sablonlarda `owner` = `OwnerPicker` (`catalogFilter: kind: Group`) -> kullanici kendi grubunu secer.
  Istenirse varsayilan: `${{ user.entity.spec.memberOf[0] }}`.
- Sablon gorunurlugu (hangi grup hangi sablonu gorur/calistirir) RBAC plugin'iyle: ornek politika (CSV):
  ```
  p, role:default/app-teams, catalog-entity, read, allow
  p, role:default/app-teams, scaffolder-template, read, allow
  p, role:default/app-teams, scaffolder-action, use, allow
  p, role:default/app-teams, scaffolder-task, create, allow
  g, group:default/<grup-1>, role:default/app-teams
  g, group:default/<grup-2>, role:default/app-teams
  ```
  Sablon bazinda kisitlama gerekiyorsa conditional policy (`IS_ENTITY_OWNER` / `HAS_LABEL`) ile.
- Argo CD / Airflow / Tekton tarafi yetkileri (grup -> proje/namespace) ayri is; ilk asamada salt-okunur gorunurluk yeter.

## 8. Sablonu kuruma cevirme listesi

Demo sablonlari: `templates/{python-airflow-job,pyspark-airflow-job,streamlit-app}`.
Kurumdaki orijinal `streamlit-app` sablonu (GitLab/OCP) kurumun kendi GitLab'indadir (bu public repoya konmadi):
**kurumdaki dogru `repoUrl` ve Harbor bicimini oradan al**. Iskeletlerdeki `harbor.example.com/proje` yer tutucudur.

| Dosya | Degisecek |
|---|---|
| `template.yaml` | `publish:github` -> `publish:gitlab` (`repoUrl: <GITLAB>?owner=<grup>&repo=...`, `repoVisibility: internal`); DAG PR'i -> `publish:gitlab:merge-request`; `topics` (GitLab destekliyorsa) veya grup; `gitAuthor*` kurum servis hesabi |
| `skeleton/catalog-info.yaml` | `gitlab.com/project-slug`; linkler Route adresleri; `owner` |
| `skeleton/deploy/...` | `deploy/k3d` -> `deploy/ocp`; imaj `<HARBOR>/...`; Harbor `imagePullSecrets`; Ingress yerine Route |
| `skeleton/Dockerfile` | Base imaj kurum mirror'undan (Harbor proxy cache); OCP rastgele UID (`USER 1001`, `HOME=/tmp` - Streamlit'te var) |
| `skeleton/.tekton/` (PaC ise) | push PipelineRun, label `backstage.io/kubernetes-id` |
| `dag/<modul>.py` | Airflow namespace/SA, `image_pull_secrets`, is namespace'i; Airflow surumune uygun import'lar |

Bilinen tuzaklar: Spark imajinda uid'nin `/etc/passwd` kaydi olmali (`useradd`), yoksa SparkSession acilmaz;
`airflow-dag-validate` benzeri task'larda root sahipli workspace -> `PYTHONPYCACHEPREFIX=/tmp/pycache`;
Airflow `dags_are_paused_at_creation: False` + DAG'de `is_paused_upon_creation=False` olmazsa yeni DAG duraklatilmis gelir.

## 9. claude.ai icin baslangic metni

```
Ekte iki sey var: (1) kurum-uyarlama.md - k3d demosunda dogruladigimiz RHDH sablon + Tekton + Argo CD + Airflow
akisinin kuruma uyarlama rehberi, (2) ocp-durum.txt - kurumdaki OCP'nin salt-okunur durum raporu.
Hedef: RHDH'de iki grubun kullanacagi Python Airflow Isi, PySpark Airflow Isi ve Streamlit sablonlarini
kurumda olusturmak; bilesen sayfasinda Kubernetes, Tekton, Argo CD sekmeleri ve Airflow/uygulama linkleri gorunsun.
1) Rapora gore mevcut durumu ozetle: RHDH surumu, kurulu plugin'ler ve ayarlari, Tekton tetikleme mekanizmasi
   (PaC/Triggers), Argo CD kurulumu ve uygulama uretimi, Airflow, gruplar/RBAC. Eksik/belirsiz olani soru olarak listele.
2) Bolum 2-8'e gore adim adim plan cikar; her adimda degisecek dosya/kaynak ve dogrulama komutu olsun.
   Ilk adim olarak en kucugunu sec: tek bir sablonun (Streamlit) kurum surumu + gorunurluk.
Kurum host adlarini ben dolduracagim; yer tutucu kullan. Uygulamadan once komutlari bana goster.
```

## 10. Adim sirasi (oneri)

1. Raporu al, claude.ai ile durumu cikar (RHDH surumu ve plugin ayarlari en kritik bilgi).
2. Mevcut izlenen bir uygulamada Tekton/Argo CD sekmelerinin neden calistigini anla (label/annotation'lar) - kalip budur.
3. **Streamlit** sablonunu kuruma cevir (en az parca: repo + build + Route + Argo). Bir test uygulamasiyla uctan uca dogrula.
4. CI tetiklemeyi bagla (PaC veya Triggers) + dongu kurali.
5. ApplicationSet (GitLab grubu) ile otomatik Application.
6. Python Airflow Isi (DAG MR'i + imaj ConfigMap'i + KubernetesPodOperator), sonra PySpark.
7. RBAC: iki grup, sablon gorunurlugu; arayuz sadelestirme.
