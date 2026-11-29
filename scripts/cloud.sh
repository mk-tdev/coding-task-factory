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
HELP
    ;;
esac
