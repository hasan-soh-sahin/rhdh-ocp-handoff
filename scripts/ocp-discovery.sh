#!/usr/bin/env bash
# OCP'deki RHDH / Tekton / Argo CD / Airflow durumunu SALT-OKUNUR toplar (hicbir sey degistirmez).
# Cikti claude.ai sohbetine yapistirilip docs/kurum-uyarlama.md ile birlikte kullanilmak icindir.
#
# Kullanim (oc login olduktan sonra):
#   bash ocp-discovery.sh > ocp-durum.txt 2>&1
#   MASK_DOMAIN=sirket.local bash ocp-discovery.sh > ocp-durum.txt 2>&1   # bu domain'i <DOMAIN> yapar
#   (bash -x KULLANMA: komut dokumunde maskelenen domain acik gorunur)
#   RHDH_NS=rhdh bash ocp-discovery.sh ...                                # RHDH namespace'i biliniyorsa
#
# Guvenlik: Secret ICERIKLERI okunmaz (yalniz adlar). ConfigMap/CR dokumlerinde token/password/secret/key
# iceren alanlarin degerleri '***' yapilir. Yine de paylasmadan once ciktiyi GOZDEN GECIR.
set -u

MASK_DOMAIN="${MASK_DOMAIN:-}"
RHDH_NS="${RHDH_NS:-}"

redact() {
  # anahtar adinda token/password/secret/apikey/privatekey/cadata/cert geciyorsa degeri maskele;
  # ${ENV} referanslari (deger degil) oldugu gibi kalir
  sed -E \
    -e 's/([A-Za-z0-9_.-]*(token|password|passwd|secret|apikey|api-key|api_key|privatekey|private-key|cadata|ca-data|cert)[A-Za-z0-9_.-]*"?[[:space:]]*[:=][[:space:]]*)[^${[:space:]][^[:space:]]*/\1***/Ig' \
    -e 's/(Bearer )[A-Za-z0-9._-]+/\1***/g' \
    -e 's/eyJ[A-Za-z0-9._-]{20,}/***JWT***/g' |
  if [ -n "$MASK_DOMAIN" ]; then sed "s/${MASK_DOMAIN//./\\.}/<DOMAIN>/g"; else cat; fi
}
h() { printf '\n==================== %s ====================\n' "$*"; }
run() { printf '$ %s\n' "$*"; eval "$@" 2>&1 | redact; }

# On kontrol: API'ye ulasilamiyorsa yuzlerce hata satiri yerine ipucu ver ve dur
if ! oc whoami >/dev/null 2>&1; then
  echo "HATA: OCP API'ye baglanilamadi: $(oc whoami 2>&1 | head -1 | redact)"
  echo "- 'Tunnel or SSL Forbidden' / proxy hatasi: HTTPS_PROXY tanimli ve API'yi de proxy'ye yolluyor."
  echo "    env | grep -i proxy"
  echo "    export NO_PROXY=\"\$NO_PROXY,<api-host>,.<domain>\" no_proxy=\"\$NO_PROXY\"   # veya: unset HTTPS_PROXY https_proxy"
  echo "- 'Unauthorized' / oturum yok: oc login <api-url>"
  exit 1
fi

h "0. Kimlik ve cluster"
run "oc whoami"
run "oc version"
run "oc get clusterversion -o custom-columns=VERSION:.status.desired.version --no-headers"
echo "--- yetkiler (yes/no)"
for chk in "list namespaces" "list backstages.rhdh.redhat.com -A" "list applications.argoproj.io -A" \
           "list pipelines.tekton.dev -A" "list configmaps -A" "create pipelineruns.tekton.dev -n default"; do
  printf '%-50s %s\n' "$chk" "$(oc auth can-i $chk 2>/dev/null)"
done

h "1. Operator'lar (OLM)"
run "oc get csv -A --no-headers -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name,PHASE:.status.phase | grep -Ei 'rhdh|backstage|developer-hub|pipelines|gitops|argocd|airflow|keycloak|sso' | sort -u -k2,2"

h "2. RHDH (Developer Hub)"
run "oc get backstage -A"
[ -z "$RHDH_NS" ] && RHDH_NS=$(oc get backstage -A --no-headers -o custom-columns=NS:.metadata.namespace 2>/dev/null | head -1)
echo "RHDH namespace: ${RHDH_NS:-<bulunamadi>}"
if [ -n "$RHDH_NS" ]; then
  echo "--- Backstage CR (spec, degerler maskeli)"
  run "oc -n $RHDH_NS get backstage -o yaml | sed -n '/^  spec:/,/^  status:/p'"
  run "oc -n $RHDH_NS get deploy,sts,pod,route -o wide"
  echo "--- RHDH imaj surumleri"
  run "oc -n $RHDH_NS get deploy -o jsonpath='{range .items[*]}{.metadata.name}{\": \"}{range .spec.template.spec.containers[*]}{.image}{\" \"}{end}{\"\n\"}{end}'"
  echo "--- ConfigMap'ler (app-config / dynamic-plugins) - icerik maskeli"
  for cm in $(oc -n "$RHDH_NS" get cm -o name 2>/dev/null | grep -Eiv 'kube-root-ca|openshift-service-ca|istio'); do
    echo "##### $cm"; oc -n "$RHDH_NS" get "$cm" -o jsonpath='{range .data.*}{@}{"\n---\n"}{end}' 2>/dev/null | head -400 | redact
  done
  echo "--- Secret ADLARI ve anahtar ADLARI (degerler okunmaz)"
  run "oc -n $RHDH_NS get secret -o go-template='{{range .items}}{{.metadata.name}} ({{.type}}): {{range \$k,\$v := .data}}{{\$k}} {{end}}{{\"\n\"}}{{end}}' | grep -v 'kubernetes.io/dockercfg\|service-account-token'"
  echo "--- Yuklu dynamic plugin'ler (pod logundan)"
  P=$(oc -n "$RHDH_NS" get pod -o name 2>/dev/null | grep -Ev 'postgres|psql' | head -1)
  [ -n "$P" ] && oc -n "$RHDH_NS" logs "$P" -c install-dynamic-plugins 2>/dev/null | grep -Ei 'installing|skipping|disabled|error' | head -80 | redact
fi

h "3. Tekton (OpenShift Pipelines)"
run "oc get tektonconfig config -o jsonpath='{.status.version}{\"\n\"}'"
run "oc get pipelines -A --no-headers | awk '{print \$1\"/\"\$2}'"
run "oc get tasks -A --no-headers 2>/dev/null | awk '{print \$1\"/\"\$2}' | head -60"
echo "--- Triggers (GitLab webhook -> EventListener)"
run "oc get eventlisteners,triggertemplates,triggerbindings,triggers -A 2>/dev/null"
run "oc get route -A | grep -i -E 'el-|eventlistener|tekton|pipelines'"
echo "--- Son PipelineRun'lar ve RHDH label'i (backstage.io/kubernetes-id)"
echo '$ oc get pipelineruns -A (son 15)'
oc get pipelineruns -A --sort-by=.metadata.creationTimestamp \
  -o 'custom-columns=NS:.metadata.namespace,NAME:.metadata.name,PIPELINE:.spec.pipelineRef.name,STATUS:.status.conditions[0].reason,K8S-ID:.metadata.labels.backstage\.io/kubernetes-id' 2>&1 | tail -15 | redact

h "4. Argo CD (OpenShift GitOps)"
run "oc get argocd -A"
run "oc get appprojects -A"
run "oc get applications -A -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name,PROJECT:.spec.project,REPO:.spec.source.repoURL,PATH:.spec.source.path,DEST-NS:.spec.destination.namespace,SYNC:.status.sync.status,HEALTH:.status.health.status"
run "oc get applicationsets -A"
echo "--- Argo CD RBAC / hesaplar (RHDH plugin'i icin salt-okunur hesap var mi?)"
for ns in $(oc get argocd -A --no-headers -o custom-columns=NS:.metadata.namespace 2>/dev/null); do
  run "oc -n $ns get argocd -o jsonpath='{range .items[*]}{.metadata.name}{\": rbac=\"}{.spec.rbac}{\" extraConfig=\"}{.spec.extraConfig}{\"\n\"}{end}'"
  run "oc -n $ns get route -o custom-columns=NAME:.metadata.name,HOST:.spec.host"
done

h "5. Airflow"
run "oc get deploy,sts -A | grep -i airflow"
run "oc get route -A | grep -i airflow"
for ns in $(oc get deploy,sts -A --no-headers 2>/dev/null | grep -i airflow | awk '{print $1}' | sort -u); do
  echo "--- $ns: imaj, executor, git-sync"
  run "oc -n $ns get deploy,sts -o jsonpath='{range .items[*]}{.metadata.name}{\": \"}{range .spec.template.spec.containers[*]}{.image}{\" \"}{end}{\"\n\"}{end}'"
  run "oc -n $ns get cm -o name | grep -i airflow"
  run "oc -n $ns get cm -o jsonpath='{range .items[*]}{.data.airflow\\.cfg}{end}' | grep -E '^\\[|executor|dags_folder|git|base_url|auth_manager' | head -40"
done

h "6. RHDH'de izlenen uygulamalar: backstage.io/kubernetes-id label'li kaynaklar"
echo '$ oc get deploy,sts,cronjob -A -l backstage.io/kubernetes-id'
oc get deploy,sts,cronjob -A -l backstage.io/kubernetes-id \
  -o 'custom-columns=NS:.metadata.namespace,KIND:.kind,NAME:.metadata.name,K8S-ID:.metadata.labels.backstage\.io/kubernetes-id' 2>&1 | redact
echo "--- RHDH Kubernetes plugin'inin SA yetkileri"
run "oc get clusterrolebinding -o wide | grep -Ei 'rhdh|backstage|developer-hub'"

h "7. Image registry (Harbor) / pull secret adlari"
run "oc get secret -A --field-selector type=kubernetes.io/dockerconfigjson --no-headers -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name | grep -Ei 'harbor|registry|robot|pull' | head -30"

h "Bitti"
echo "Ciktiyi paylasmadan once host adlarini/kurum bilgisini kontrol et (MASK_DOMAIN ile maskeleyebilirsin)."
