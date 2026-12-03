#!/usr/bin/env bash
# Run the task factory on a GCP VM instead of the laptop.
# Settings come from .env.cloud (git-ignored). See docs/cloud-runner.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${CLOUD_ENV:-$ROOT/.env.cloud}"
[[ -f "$ENV_FILE" ]] || { echo "Missing $ENV_FILE. Copy .env.cloud.example and fill it in." >&2; exit 1; }
# shellcheck disable=SC1090
source "$ENV_FILE"
: "${GCP_ACCOUNT:?}" "${GCP_PROJECT:?}" "${GCP_ZONE:?}" "${VM_NAME:?}" "${VM_USER:?}"
REMOTE_DIR="${REMOTE_DIR:-innodata}"
DASH_PORT="${DASH_PORT:-8765}"
KEY="$HOME/.ssh/google_compute_engine"
KNOWN="$HOME/.ssh/google_compute_known_hosts"
export CLOUDSDK_CORE_ACCOUNT="$GCP_ACCOUNT"
G=(--project "$GCP_PROJECT" --zone "$GCP_ZONE")
REGION="${GCP_ZONE%-*}"
STOP_POLICY="${STOP_POLICY:-nightly-stop}"
DEMO_PORT="${DEMO_PORT:-8766}"
demo_host() { echo "$(ip | tr . -).sslip.io"; }

ip() { gcloud compute instances describe "$VM_NAME" "${G[@]}" --format='value(networkInterfaces[0].accessConfigs[0].natIP)'; }
state() { gcloud compute instances describe "$VM_NAME" "${G[@]}" --format='value(status)'; }
remote() { ssh -i "$KEY" -o UserKnownHostsFile="$KNOWN" -o StrictHostKeyChecking=accept-new "$@"; }
need_running() { [[ "$(state)" == "RUNNING" ]] || { echo "VM is $(state). Run: scripts/cloud.sh up" >&2; exit 1; }; }

EXCLUDES=(--exclude '.venv/' --exclude '.harbor-venv/' --exclude '.harbor025-venv/' --exclude '.pytest_cache/'
          --exclude '__pycache__/' --exclude '.DS_Store' --exclude '.env.cloud'
          --exclude 'artifacts/agent-study/*/jobs/' --exclude 'artifacts/agent-study/*/tasks/')

case "${1:-help}" in
  up)
    gcloud compute instances start "$VM_NAME" "${G[@]}" --quiet >/dev/null
    echo "VM running at $(ip). Mission control: scripts/cloud.sh dash" ;;
  down)
    gcloud compute instances stop "$VM_NAME" "${G[@]}" --quiet >/dev/null
    echo "VM stopped. Only the disk bills now." ;;
  status)
    echo "VM $VM_NAME: $(state)  IP: $(ip)"
    gcloud compute resource-policies describe "$STOP_POLICY" --project "$GCP_PROJECT" --region "$REGION" \
      --format='value(instanceSchedulePolicy.vmStopSchedule.schedule,instanceSchedulePolicy.timeZone)' 2>/dev/null \
      | awk '{printf "Auto-stop: cron \"%s %s %s %s %s\" (%s); auto-start: never\n",$1,$2,$3,$4,$5,$6}' || echo "Auto-stop: not set" ;;
  autostop)
    # scripts/cloud.sh autostop [HOUR] [TIMEZONE]  stop the VM every day at HOUR:00 (default 23, Asia/Singapore).
    # There is deliberately no start schedule: the VM only starts with `scripts/cloud.sh up`.
    hour="${2:-23}"; tz="${3:-${STOP_TZ:-Asia/Singapore}}"
    number=$(gcloud projects describe "$GCP_PROJECT" --format='value(projectNumber)')
    gcloud projects add-iam-policy-binding "$GCP_PROJECT" --condition=None --quiet \
      --member="serviceAccount:service-$number@compute-system.iam.gserviceaccount.com" \
      --role=roles/compute.instanceAdmin.v1 >/dev/null
    if gcloud compute resource-policies describe "$STOP_POLICY" --project "$GCP_PROJECT" --region "$REGION" >/dev/null 2>&1; then
      gcloud compute instances remove-resource-policies "$VM_NAME" "${G[@]}" --resource-policies="$STOP_POLICY" --quiet >/dev/null 2>&1 || true
      gcloud compute resource-policies delete "$STOP_POLICY" --project "$GCP_PROJECT" --region "$REGION" --quiet >/dev/null
    fi
    gcloud compute resource-policies create instance-schedule "$STOP_POLICY" --project "$GCP_PROJECT" --region "$REGION" \
      --description "Daily stop at $hour:00 $tz; never auto-start" --vm-stop-schedule="0 $hour * * *" --timezone="$tz" >/dev/null
    gcloud compute instances add-resource-policies "$VM_NAME" "${G[@]}" --resource-policies="$STOP_POLICY" >/dev/null
    echo "VM $VM_NAME now stops every day at $hour:00 ($tz). It starts only with: scripts/cloud.sh up" ;;
  ssh)
    need_running; shift; remote -t "$VM_USER@$(ip)" "${@:-}" ;;
  sync)
    need_running
    rsync -azu --stats -e "ssh -i $KEY -o UserKnownHostsFile=$KNOWN" "${EXCLUDES[@]}" \
      "$ROOT/" "$VM_USER@$(ip):~/$REMOTE_DIR/" | grep -E 'Number of files transferred|Total transferred' ;;
  pull)
    # Copy results back without overwriting newer local files. Default: release, docs, research, artifacts.
    need_running; shift
    paths=("${@:-submission/release docs research artifacts}")
    for p in ${paths[*]}; do
      rsync -azu -e "ssh -i $KEY -o UserKnownHostsFile=$KNOWN" "${EXCLUDES[@]}" \
        "$VM_USER@$(ip):~/$REMOTE_DIR/$p/" "$ROOT/$p/"
      echo "pulled $p"
    done ;;
  job)
    # scripts/cloud.sh job NAME COMMAND...  runs detached; log in artifacts/NAME.log
    need_running; shift; name="$1"; shift
    remote "$VM_USER@$(ip)" "cd ~/$REMOTE_DIR && export PATH=\$HOME/.local/bin:\$PATH && nohup setsid bash -lc $(printf '%q' "$*") > artifacts/$name.log 2>&1 < /dev/null & echo started $name, log artifacts/$name.log" ;;
  dash)
    need_running
    remote "$VM_USER@$(ip)" "systemctl is-active --quiet mission-control || sudo systemctl start mission-control"
    echo "Mission control: http://localhost:$DASH_PORT  (Ctrl-C closes the tunnel)"
    (sleep 2; open "http://localhost:$DASH_PORT" 2>/dev/null || true) &
    remote -N -L "$DASH_PORT:127.0.0.1:$DASH_PORT" "$VM_USER@$(ip)" ;;
  install-dashboard)
    need_running
    remote "$VM_USER@$(ip)" "sudo tee /etc/systemd/system/mission-control.service >/dev/null <<UNIT
[Unit]
Description=Task factory mission control (localhost only)
After=network-online.target docker.service

[Service]
User=$VM_USER
WorkingDirectory=/home/$VM_USER/$REMOTE_DIR
ExecStart=/usr/bin/python3 /home/$VM_USER/$REMOTE_DIR/scripts/mission_control.py --root /home/$VM_USER/$REMOTE_DIR --port $DASH_PORT
Environment=PATH=/home/$VM_USER/.local/bin:/usr/local/bin:/usr/bin:/bin
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload && sudo systemctl enable --now mission-control && systemctl is-active mission-control" ;;
  install-demo)
    # Password-protected live mission control at https://<ip>.sslip.io (redacted view, separate service).
    need_running
    addr=$(ip)
    gcloud compute addresses describe demo-ip --project "$GCP_PROJECT" --region "$REGION" >/dev/null 2>&1 ||
      gcloud compute addresses create demo-ip --project "$GCP_PROJECT" --region "$REGION" --addresses="$addr" >/dev/null
    gcloud compute firewall-rules describe allow-demo-web --project "$GCP_PROJECT" >/dev/null 2>&1 ||
      gcloud compute firewall-rules create allow-demo-web --project "$GCP_PROJECT" --allow=tcp:80,tcp:443 \
        --target-tags=demo-web --description="Caddy for the mission control demo" >/dev/null
    gcloud compute instances add-tags "$VM_NAME" "${G[@]}" --tags=demo-web >/dev/null
    auth="${DEMO_AUTH:-off}"   # off: open to anyone (read-only, redacted); on: basic auth
    if [[ "$auth" == on && -z "${DEMO_PASSWORD:-}" ]]; then
      DEMO_USER="${DEMO_USER:-judge}"; DEMO_PASSWORD="$(openssl rand -base64 18 | tr -d '/+=' | cut -c1-16)"
      printf '\nDEMO_USER=%s\nDEMO_PASSWORD=%s\n' "$DEMO_USER" "$DEMO_PASSWORD" >> "$ENV_FILE"
    fi
    host="$(demo_host)"
    printf '%s\n' "$( [[ "$auth" == on ]] && echo "${DEMO_PASSWORD:-}" )" | remote "$VM_USER@$addr" "set -e
      read -r pw
      command -v caddy >/dev/null || {
        sudo apt-get install -y -qq debian-keyring debian-archive-keyring apt-transport-https curl >/dev/null
        curl -1sLf https://dl.cloudsmith.io/public/caddy/stable/gpg.key | sudo gpg --batch --yes --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
        curl -1sLf https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt | sudo tee /etc/apt/sources.list.d/caddy-stable.list >/dev/null
        sudo apt-get update -qq && sudo apt-get install -y -qq caddy >/dev/null; }
      hash=\$( [ -n \"\$pw\" ] && caddy hash-password --plaintext \"\$pw\" || true )
      sudo tee /etc/systemd/system/mission-control-public.service >/dev/null <<UNIT
[Unit]
Description=Task factory mission control, redacted view for the demo (localhost only)
After=network-online.target docker.service

[Service]
User=$VM_USER
WorkingDirectory=/home/$VM_USER/$REMOTE_DIR
ExecStart=/usr/bin/python3 /home/$VM_USER/$REMOTE_DIR/scripts/mission_control.py --root /home/$VM_USER/$REMOTE_DIR --port $DEMO_PORT --public
Environment=PATH=/home/$VM_USER/.local/bin:/usr/local/bin:/usr/bin:/bin
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
      sudo tee /etc/caddy/Caddyfile >/dev/null <<CADDY
$host {
	$( [[ "$auth" == on ]] && printf 'basic_auth {\n\t\t%s $hash\n\t}' "$DEMO_USER" )
	header Cache-Control no-store
	reverse_proxy 127.0.0.1:$DEMO_PORT
}
CADDY
      sudo systemctl daemon-reload && sudo systemctl enable --now mission-control-public >/dev/null 2>&1
      sudo systemctl restart mission-control-public && sudo systemctl reload-or-restart caddy"
    if [[ "$auth" == on ]]; then echo "Live demo: https://$host  (user: $DEMO_USER, password in .env.cloud)"
    else echo "Live demo: https://$host  (open, no login)"; fi ;;
  snapshot)
    # Refresh the public, static mission control page published on GitHub Pages.
    need_running
    remote "$VM_USER@$(ip)" "cd ~/$REMOTE_DIR && python3 scripts/mission_control.py --root . --snapshot docs/mission-control.html"
    rsync -az -e "ssh -i $KEY -o UserKnownHostsFile=$KNOWN" "$VM_USER@$(ip):~/$REMOTE_DIR/docs/mission-control*.html" "$ROOT/docs/"
    echo "Updated docs/mission-control.html (3D) and docs/mission-control-classic.html. Commit and push to publish it on GitHub Pages." ;;
  install-idle)
    # scripts/cloud.sh install-idle [MINUTES]  the VM powers itself off after MINUTES (default 30) with no
    # reviewer visits, unless a factory job, a Docker container or an SSH session is active, or keepawake is on.
    need_running
    minutes="${2:-${IDLE_MINUTES:-30}}"
    remote "$VM_USER@$(ip)" "set -e
      sudo tee /usr/local/bin/runner-idle-check >/dev/null <<'CHECK'
#!/bin/bash
# Power off after IDLE_MIN quiet minutes. Installed by scripts/cloud.sh install-idle.
set -u
IDLE_MIN=\${IDLE_MIN:-30}
HOME_DIR=/home/$VM_USER
now=\$(date +%s)
boot=\$(( now - \$(cut -d. -f1 /proc/uptime) ))
visit=\$(stat -c %Y \$HOME_DIR/.mission-control-last-visit 2>/dev/null || echo 0)
last=\$(( visit > boot ? visit : boot ))
idle=\$(( (now - last) / 60 ))
busy=()
[ -e \$HOME_DIR/.keep-awake ] && busy+=(keepawake)
pgrep -f 'task_factory|record_campaign|agent_study|extend_release|verify-package|harbor run|pytest|codex exec' >/dev/null && busy+=(job)
[ -n \"\$(docker ps -q 2>/dev/null)\" ] && busy+=(containers)
[ \"\$(ss -Htn state established '( sport = :22 )' | wc -l)\" -gt 0 ] && busy+=(ssh)
if [ \${#busy[@]} -gt 0 ]; then echo \"idle \${idle}m, busy: \${busy[*]}\"; exit 0; fi
echo \"idle \${idle}m of \${IDLE_MIN}m\"
if [ \$idle -ge \$IDLE_MIN ]; then logger -t runner-idle \"no visitors for \${idle}m, powering off\"; systemctl poweroff; fi
CHECK
      sudo chmod 755 /usr/local/bin/runner-idle-check
      sudo tee /etc/systemd/system/runner-idle.service >/dev/null <<UNIT
[Unit]
Description=Power the runner off when nobody has visited for a while

[Service]
Type=oneshot
Environment=IDLE_MIN=$minutes
ExecStart=/usr/local/bin/runner-idle-check
UNIT
      sudo tee /etc/systemd/system/runner-idle.timer >/dev/null <<UNIT
[Unit]
Description=Check runner idleness every 2 minutes

[Timer]
OnBootSec=5min
OnUnitActiveSec=2min

[Install]
WantedBy=timers.target
UNIT
      sudo systemctl daemon-reload && sudo systemctl enable --now runner-idle.timer >/dev/null 2>&1
      sudo systemctl enable mission-control-public caddy docker >/dev/null 2>&1 || true
      sudo systemctl start runner-idle.service; journalctl -u runner-idle.service -n 1 --no-pager -o cat"
    echo "Idle sleep on: the VM powers off after $minutes quiet minutes (keepawake on to pause it)." ;;
  keepawake)
    # scripts/cloud.sh keepawake on|off  pause idle sleep, e.g. while recording or running long jobs by hand.
    need_running
    case "${2:-}" in
      on) remote "$VM_USER@$(ip)" 'touch ~/.keep-awake' && echo "Keep-awake ON: idle sleep paused (the nightly stop still applies)." ;;
      off) remote "$VM_USER@$(ip)" 'rm -f ~/.keep-awake' && echo "Keep-awake OFF: the VM sleeps after quiet minutes again." ;;
      *) remote "$VM_USER@$(ip)" '[ -e ~/.keep-awake ] && echo "keep-awake: on" || echo "keep-awake: off"; sudo /usr/local/bin/runner-idle-check | sed "s/^/now: /"' ;;
    esac ;;
  install-gate)
    # Cloud Run wake gate (gate/): always reachable, starts the VM for visitors, then proxies to it.
    sa="ctf-gate@$GCP_PROJECT.iam.gserviceaccount.com"; role="projects/$GCP_PROJECT/roles/ctfGateWaker"
    gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project "$GCP_PROJECT" >/dev/null
    gcloud iam service-accounts describe "$sa" --project "$GCP_PROJECT" >/dev/null 2>&1 ||
      gcloud iam service-accounts create ctf-gate --project "$GCP_PROJECT" --display-name "Wake gate: may only get and start ctf-runner" >/dev/null
    gcloud iam roles describe ctfGateWaker --project "$GCP_PROJECT" >/dev/null 2>&1 ||
      gcloud iam roles create ctfGateWaker --project "$GCP_PROJECT" --title "Wake gate" \
        --permissions compute.instances.get,compute.instances.start,compute.instances.resume --quiet >/dev/null
    gcloud compute instances add-iam-policy-binding "$VM_NAME" "${G[@]}" --member "serviceAccount:$sa" --role "$role" --quiet >/dev/null
    # The image builds under its own account, so the default compute account (the VM's) gains nothing.
    builder="ctf-gate-builder@$GCP_PROJECT.iam.gserviceaccount.com"
    gcloud iam service-accounts describe "$builder" --project "$GCP_PROJECT" >/dev/null 2>&1 || {
      gcloud iam service-accounts create ctf-gate-builder --project "$GCP_PROJECT" --display-name "Builds the wake gate image" >/dev/null
      gcloud projects add-iam-policy-binding "$GCP_PROJECT" --member "serviceAccount:$builder" --role roles/run.builder --condition=None --quiet >/dev/null; }
    gcloud run deploy "${GATE_SERVICE:-factory-gate}" --project "$GCP_PROJECT" --region "$REGION" --source "$ROOT/gate" \
      --service-account "$sa" --build-service-account "projects/$GCP_PROJECT/serviceAccounts/$builder" --allow-unauthenticated --min-instances 0 --max-instances 2 --memory 256Mi --cpu 1 \
      --set-env-vars "GATE_PROJECT=$GCP_PROJECT,GATE_ZONE=$GCP_ZONE,GATE_INSTANCE=$VM_NAME,GATE_UPSTREAM=https://$(demo_host),GATE_SNAPSHOT_URL=https://${PAGES_URL:-}/docs/mission-control.html" \
      --quiet
    echo "Gate: $(gcloud run services describe "${GATE_SERVICE:-factory-gate}" --project "$GCP_PROJECT" --region "$REGION" --format='value(status.url)')" ;;
  map-domain)
    # scripts/cloud.sh map-domain factory.example.com  point a custom domain at the gate (domain must be verified).
    domain="${2:-${GATE_DOMAIN:?give a domain}}"
    gcloud beta run domain-mappings describe --domain "$domain" --project "$GCP_PROJECT" --region "$REGION" >/dev/null 2>&1 ||
      gcloud beta run domain-mappings create --service "${GATE_SERVICE:-factory-gate}" --domain "$domain" --project "$GCP_PROJECT" --region "$REGION" --quiet
    echo "DNS records to add at your DNS host:"
    gcloud beta run domain-mappings describe --domain "$domain" --project "$GCP_PROJECT" --region "$REGION" \
      --format='table(status.resourceRecords[].type,status.resourceRecords[].name,status.resourceRecords[].rrdata)' ;;
  demo)
    echo "Static (always on):  https://${PAGES_URL:-<user>.github.io/<repo>}/"
    if [[ "${DEMO_AUTH:-off}" == on ]]; then echo "Live (while the VM runs): https://$(demo_host)  user: ${DEMO_USER:-judge}  password: ${DEMO_PASSWORD:-<run install-demo>}"
    else echo "Live (while the VM runs): https://$(demo_host)  (no login)"; fi ;;
  *)
    cat <<'HELP'
Usage: scripts/cloud.sh COMMAND
  up                 start the VM
  down               stop the VM (do this when idle)
  status             show VM state, IP and auto-stop schedule
  autostop [H] [TZ]  stop the VM daily at H:00 (default 23, Asia/Singapore); never auto-starts
  ssh [CMD]          open a shell, or run CMD
  sync               copy this checkout to the VM
  pull [PATHS]       copy results back (only newer files)
  job NAME CMD...    run CMD detached on the VM, logging to artifacts/NAME.log
  dash               open mission control through an SSH tunnel
  install-dashboard  install mission control as a service (once)
  install-demo       password-protected live mission control over HTTPS (once)
  snapshot           refresh docs/mission-control.html (static page for GitHub Pages)
  demo               print the demo links and login
  install-gate       deploy the Cloud Run wake gate (always-on link that wakes the VM)
  map-domain DOMAIN  point a custom domain (e.g. factory.example.com) at the gate
  install-idle [MIN] power the VM off after MIN quiet minutes (default 30)
  keepawake on|off   pause or resume idle sleep (no argument: show state)
HELP
    ;;
esac
