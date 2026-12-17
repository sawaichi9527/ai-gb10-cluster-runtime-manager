#!/usr/bin/env bash
# =====================================================================
# cluster-common.sh — shared env load + data-driven cluster-profile loader
# for ai-gb10-cluster. Sourced by every scripts/cluster-* entrypoint.
# NOT meant to be run alone.
#
# Architecture:
#   cluster-profiles.d/<id>.conf  = authoritative per-profile data
#     (image, model rels, context/concurrency/GMU, model-specific vLLM
#      args). TP2 orchestration layer stays model-agnostic; it only
#      consumes the resolved profile.
# =====================================================================
set -Eeuo pipefail

# ---- resolve this script dir (repo root/scripts) independent of CWD ----
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
PROFILE_DIR="${REPO_DIR}/cluster-profiles.d"

# ---- load cluster.env if present (gitignored) else defaults from example ----
ENV_FILE="${HOME}/docker-stacks/config/cluster.env"
if [[ -f "${ENV_FILE}" ]]; then
  # shellcheck disable=SC1090
  source "${ENV_FILE}"
else
  # shellcheck disable=SC1090
  source "${REPO_DIR}/cluster.env.example"
fi

: "${MASTER_ADDR:?cluster.env missing MASTER_ADDR}"
: "${MASTER_PORT:?cluster.env missing MASTER_PORT}"
: "${API_PORT:=1234}"
# Mgmt-LAN IPs (documentation/telemetry); fall back to interconnect.
: "${NODE0_MGMT:=${NODE0_IP:-127.0.0.1}}"
: "${NODE1_MGMT:=${NODE1_IP:-127.0.0.1}}"
# Cluster-global default image (fallback; a cluster profile may override).
# 2026-12-15 is the current aeon pin (vLLM 0.35.0; shared by 27b/35b cluster
# and the single lanes' standalone.env AEON_IMAGE). Older dated tags stay
# referenced in the profiles' rollback notes; do not point this fallback there.
: "${IMG:=ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8}"

# ---- SUDO_PASS: prefer env, else prompt on first docker use (lazy) ----
# Lazy so read-only/registry commands (gb10 list|inspect|help, profiles)
# never hang on a password prompt. Only sdk()/sudo_pass() trigger it.
_sudo_pass(){
  if [[ -n "${SUDO_PASS:-}" || "${_SUDO_DONE:-}" == "1" ]]; then
    echo "$SUDO_PASS"; return
  fi
  if [[ -t 0 ]]; then
    read -rsp "sudo password for docker on both nodes: " SUDO_PASS
    echo >&2 ""
  else
    echo "ERROR: SUDO_PASS is required (export it or add to cluster.env)" >&2
    exit 1
  fi
  _SUDO_DONE=1
  echo "$SUDO_PASS"
}
sudo_pass(){ _sudo_pass; }

# ---- docker helper (sudo on local Node0) ----
sdk(){ echo "$(sudo_pass)" | sudo -S "$@" 2>/dev/null; }

# ---- auth for the vLLM API (_API_KEY != EMPTY means auth required) ----
# api_curl <url> [curl args...] — run curl with the optional Bearer header.
api_curl(){
  local url="$1"; shift
  if [[ -n "${VLLM_API_KEY:-}" && "${VLLM_API_KEY}" != "EMPTY" ]]; then
    curl -fsS -H "Authorization: Bearer ${VLLM_API_KEY}" "$@" "${url}"
  else
    curl -fsS "$@" "${url}"
  fi
}

_DEFAULT_MODELS_BASE="${NODE0_MODELS_BASE:-$HOME/docker-stacks/models}"

# Unified node-local log root for ALL runtimes (cluster + single). Boot logs
# and container-log captures land under ${LOG_BASE}/<profile>/. Kept out of
# the per-stack dirs so a single tree can be read/tailed at once.
LOG_BASE="${NODE0_LOG_BASE:-$HOME/docker-stacks/logs}"

# =====================================================================
# Cluster profile registry (data-driven) — replaces the old hard-coded
# set_profile() case table.
# =====================================================================

# list_cluster_profiles -> sorted list of PROFILE_IDs from cluster-profiles.d
list_cluster_profiles(){
  local f id
  ( shopt -s nullglob
    for f in "${PROFILE_DIR}"/*.conf; do
      id="$(basename "$f" .conf)"
      [[ -n "$id" ]] && echo "$id"
    done
  ) | sort -u
}

# valid_cluster_profile <id>
valid_cluster_profile(){
  local id
  for id in $(list_cluster_profiles); do
    [[ "$id" == "$1" ]] && return 0
  done
  return 1
}

# load_profile <id> — source the conf, resolve BODY/DRAF and per-profile
# image into PROFILE_* state. Fails safely on unknown/placeholder.
# Resolved outputs:
#   PROFILE   PROFILE_ID
#   BODY DRAF (absolute model dirs)
#   IMG       (resolved per-profile image)
#   MAXLEN NUMSEQ BATCHED GMU NSPEC
#   KV_DTYPE ATTN_BACKEND ... (model-specific settings)
load_profile(){
  local id="$1"
  local conf="${PROFILE_DIR}/${id}.conf"
  if [[ ! -f "$conf" ]]; then
    echo "ERROR: unknown cluster profile '$id' (known: $(list_cluster_profiles | tr '\n' ' '))" >&2
    exit 2
  fi
  # reset state so a partial conf can't leak a previous profile
  unset PROFILE_ID DISPLAY_NAME PLACEHOLDER IMAGE IMG_SHA256 IMG_SHA256_NODE1 LAUNCH_STYLE BODY_REL DRAF_REL \
        MAXLEN NUMSEQ BATCHED GMU NSPEC \
        KV_DTYPE ATTN_BACKEND LINEAR_BACKEND MOE_BACKEND \
        SPEC_METHOD SPEC_ATTN_BACKEND NSPEC GRAPH_MODE \
        REASONING_PARSER TOOL_CALL_PARSER ENABLE_AUTO_TOOL_CHOICE \
        ENABLE_CHUNKED_PREFILL ENABLE_PREFIX_CACHING \
        QUANTIZATION SPEC_CONFIG PASS_CONFIG COMPILATION_JSON CUDAGRAPH_CAPTURE \
        EXTRA_ARGS EXTRA_ENV EXTRA_MOUNTS CMD_WRAPPER SYNC_DIRS CAP_ADD ULIMITS \
        SECURITY_OPT \
        AUTOTUNE_CACHE_REL STACK_DIR COMPOSE_FILE HEALTH_TIMEOUT \
        KIT_DIR KIT_START KIT_STOP KIT_LOG_NAME KIT_HEAD_CONTAINER KIT_WORKER_CONTAINER \
        SERVED_MODEL EXTRA_MODEL_DIRS \
        DISABLE_CUSTOM_ALL_REDUCE SHM_SIZE ENGINE MODELS_BASE 2>/dev/null || true
  # shellcheck disable=SC1090
  source "$conf"
  MODELS_BASE="${MODELS_BASE:-${_DEFAULT_MODELS_BASE}}"
  ENGINE="${ENGINE:-vllm}"   # vllm is the only engine (the SGLang launcher was removed 2026-09-20)
  # Launch mechanism. compose = render a compose file from this profile (the
  # default, used by every model lane). kit = the profile names its own
  # two-node launcher via KIT_DIR/KIT_START (e.g. an upstream recipe kit);
  # cluster-up runs it instead of rendering compose. Unset => unchanged.
  LAUNCH_STYLE="${LAUNCH_STYLE:-compose}"
  SERVED_MODEL="${SERVED_MODEL:-aeon}"   # model id used by cluster-smoke
  # Normalise the optional extra-integrity array so `${#EXTRA_MODEL_DIRS[@]}`
  # is safe under `set -u` even when a profile does not declare it.
  EXTRA_MODEL_DIRS=("${EXTRA_MODEL_DIRS[@]+"${EXTRA_MODEL_DIRS[@]}"}")
  PROFILE="${PROFILE_ID:?cluster profile missing PROFILE_ID}"
  if [[ "${PLACEHOLDER:-false}" == "true" ]]; then
    PROFILE_PLACEHOLDER="true"
  else
    PROFILE_PLACEHOLDER="false"
  fi
  # Per-profile image override; fall back to cluster-global cluster.env IMG.
  if [[ -n "${IMAGE:-}" ]]; then
    IMG="$IMAGE"
  fi
  # Node-local stack dir (mirrors runtimes.d/STACK_DIR): holds the materialized
  # compose file, the staged patch dir, etc. Unset => the launcher falls back to
  # a temporary render (unchanged behaviour for profiles that do not set it).
  if [[ -n "${STACK_DIR:-}" ]]; then
    : "${COMPOSE_FILE:=docker-compose.${PROFILE}.yml}"
    [[ "${COMPOSE_FILE:0:1}" == "/" ]] || COMPOSE_FILE="${STACK_DIR}/${COMPOSE_FILE}"
  fi
  # Resolve model dirs from MODELS_BASE + relative rels.
  if [[ "${PROFILE_PLACEHOLDER}" == "true" ]]; then
    BODY="${BODY_REL:-}"
    DRAF="${DRAF_REL:-}"
    return 0
  fi
  : "${BODY_REL:?cluster profile $PROFILE missing BODY_REL}"
  : "${IMG:?cluster profile $PROFILE has no image; set IMAGE or cluster.env IMG}"
  BODY="${MODELS_BASE}/${BODY_REL}"
  # Drafter is optional (empty DRAF_REL => no /drafter mount, no spec decode).
  DRAF=""
  if [[ -n "${DRAF_REL:-}" ]]; then
    DRAF="${MODELS_BASE}/${DRAF_REL}"
  fi
  export PROFILE PROFILE_PLACEHOLDER ENGINE
}

# =====================================================================
# build_vllm_args <rank> -> sets VLLM_ARGS (bash array)
#   rank=0 : API server (port + reasoning/tool parsers + api-key)
#   rank=1 : headless worker (no parser / no api-key)
# Both ranks consume the SAME resolved profile data; only rank-specific
# fields differ. Model-specific settings are profile-owned, never
# re-hard-coded here.
# =====================================================================
build_vllm_args(){
  local rank="$1"

  VLLM_ARGS=(--served-model-name aeon)
  # rank0 serves the API (binds 0.0.0.0:<port>); rank1 is a headless worker.
  # --host/--port are rank0-only, matching the verified pre-refactor argv.
  [[ "$rank" == "0" ]] && VLLM_ARGS+=(--host 0.0.0.0 --port "${API_PORT}")
  [[ "$rank" == "1" ]] && VLLM_ARGS+=(--headless)
  VLLM_ARGS+=(
    --tensor-parallel-size 2
    --nnodes 2
    --node-rank "${rank}"
    --master-addr "${MASTER_ADDR}"
    --master-port "${MASTER_PORT}"
    --kv-cache-dtype "${KV_DTYPE:-fp8_e4m3}"
    --max-model-len "${MAXLEN}"
    --max-num-seqs "${NUMSEQ}"
  )
  # --max-num-batched-tokens is profile-optional: when BATCHED is unset the
  # loader omits the flag and vLLM picks its own default (some recipes, e.g.
  # mimo26flash, are tuned without it). Splitting the array here keeps the
  # emitted argv byte-identical for every profile that does set BATCHED.
  [[ -n "${BATCHED:-}" ]] && VLLM_ARGS+=(--max-num-batched-tokens "${BATCHED}")
  VLLM_ARGS+=(
    --gpu-memory-utilization "${GMU}"
  )
  # Quantization flag is profile-overridable (data stays in the conf).
  #   unset          -> historical default: --quantization compressed-tensors
  #   QUANTIZATION=X -> --quantization X
  #   QUANTIZATION=none -> omit the flag entirely (checkpoints whose HF
  #   config already carries their own quant method).
  if [[ -n "${QUANTIZATION:-}" && "${QUANTIZATION}" != "none" ]]; then
    VLLM_ARGS+=(--quantization "${QUANTIZATION}")
  elif [[ -z "${QUANTIZATION:-}" ]]; then
    VLLM_ARGS+=(--quantization compressed-tensors)
  fi
  # Custom all-reduce disable is the historical behavior; a profile may opt
  # out (DISABLE_CUSTOM_ALL_REDUCE=false) to follow a recipe contract.
  [[ "${DISABLE_CUSTOM_ALL_REDUCE:-true}" == "true" ]] \
    && VLLM_ARGS+=(--disable-custom-all-reduce)
  # Profile-owned backend overrides (empty/unset => vLLM auto default).
  [[ -n "${ATTN_BACKEND:-}" ]] && VLLM_ARGS+=(--attention-backend "${ATTN_BACKEND}")
  [[ -n "${LINEAR_BACKEND:-}" ]] && VLLM_ARGS+=(--linear-backend "${LINEAR_BACKEND}")
  [[ -n "${MOE_BACKEND:-}" ]] && VLLM_ARGS+=(--moe-backend "${MOE_BACKEND}")
  # Chunked prefill / prefix caching are profile-optional: when unset the loader
  # emits neither flag and vLLM's own default applies (both default on in v1).
  # Set them explicitly to pin: "true"/"false". Every current profile sets both,
  # so this stays a no-op for them (byte-identical render).
  [[ "${ENABLE_CHUNKED_PREFILL:-}" == "true" ]] && VLLM_ARGS+=(--enable-chunked-prefill)
  if [[ -n "${ENABLE_PREFIX_CACHING:-}" ]]; then
    if [[ "${ENABLE_PREFIX_CACHING}" == "true" ]]; then
      VLLM_ARGS+=(--enable-prefix-caching)
    else
      VLLM_ARGS+=(--no-enable-prefix-caching)
    fi
  fi
  # Compilation config: a profile-owned raw COMPILATION_JSON wins verbatim
  # (e.g. the qwen38flash eager recipe: {"mode":0,"cudagraph_mode":"FULL_DECODE_ONLY"}).
  # Otherwise the base template, with optional profile-owned PASS_CONFIG
  # (raw JSON) merged as the "pass_config" value (0.29 B0 recipe).
  if [[ -n "${COMPILATION_JSON:-}" ]]; then
    VLLM_ARGS+=(--compilation-config "${COMPILATION_JSON}")
  elif [[ -n "${PASS_CONFIG:-}" ]]; then
    VLLM_ARGS+=(--compilation-config "{\"cudagraph_mode\":\"${GRAPH_MODE:-FULL_AND_PIECEWISE}\",\"pass_config\":${PASS_CONFIG}}")
  else
    VLLM_ARGS+=(--compilation-config "{\"cudagraph_mode\":\"${GRAPH_MODE:-FULL_AND_PIECEWISE}\"}")
  fi
  [[ -n "${CUDAGRAPH_CAPTURE:-}" ]] \
    && VLLM_ARGS+=(--max-cudagraph-capture-size "${CUDAGRAPH_CAPTURE}")
  # Speculative decode: a profile-owned raw SPEC_CONFIG JSON wins over the
  # template (e.g. same-model DSpark drafts that need no /drafter mount);
  # the template path stays the default for /drafter-style profiles.
  if [[ -n "${SPEC_CONFIG:-}" ]]; then
    VLLM_ARGS+=(--speculative-config "${SPEC_CONFIG}")
  elif [[ -n "${SPEC_METHOD:-}" && "${SPEC_METHOD}" != "none" && -n "${DRAF:-}" ]]; then
    VLLM_ARGS+=(--speculative-config "{\"method\":\"${SPEC_METHOD}\",\"model\":\"/drafter\",\"num_speculative_tokens\":${NSPEC:-1},\"attention_backend\":\"${SPEC_ATTN_BACKEND:-TRITON_ATTN}\"}")
  fi
  # API-serving rank only: parsers + optional tool choice.
  if [[ "$rank" == "0" ]]; then
    [[ -n "${REASONING_PARSER:-}" ]] && VLLM_ARGS+=(--reasoning-parser "${REASONING_PARSER}")
    [[ -n "${TOOL_CALL_PARSER:-}" ]] && VLLM_ARGS+=(--tool-call-parser "${TOOL_CALL_PARSER}")
    [[ "${ENABLE_AUTO_TOOL_CHOICE:-false}" == "true" ]] && VLLM_ARGS+=(--enable-auto-tool-choice)
  fi
  VLLM_ARGS+=(--trust-remote-code)
  # Verbatim profile-owned extras (bash array EXTRA_ARGS in the conf).
  [[ -n "${EXTRA_ARGS+x}" ]] && VLLM_ARGS+=("${EXTRA_ARGS[@]}")
  if [[ "$rank" == "0" && "${VLLM_API_KEY:-EMPTY}" != "EMPTY" && -n "${VLLM_API_KEY:-}" ]]; then
    VLLM_ARGS+=(--api-key "${VLLM_API_KEY}")
  fi
  export VLLM_ARGS
}

# =====================================================================
# build_docker_env <rank> -> sets DOCKER_ENV_EXTRA (array), DOCKER_MOUNTS
# =====================================================================
build_docker_env(){
  local rank="$1"
  local host_ip ib_hca ib_gid
  if [[ "$rank" == "0" ]]; then
    host_ip="${NODE0_IP}"; ib_hca="${NODE0_IB_HCA:-$NCCL_IB_HCA}"; ib_gid="${NODE0_IB_GID_INDEX:-$NCCL_IB_GID_INDEX}"
  else
    host_ip="${NODE1_IP}"; ib_hca="${NODE1_IB_HCA:-$NCCL_IB_HCA}"; ib_gid="${NODE1_IB_GID_INDEX:-$NCCL_IB_GID_INDEX}"
  fi
  DOCKER_ENV_EXTRA=(
    -e "VLLM_HOST_IP=${host_ip}"
    -e "NCCL_SOCKET_IFNAME=${NCCL_SOCKET_IFNAME}"
    -e "GLOO_SOCKET_IFNAME=${NCCL_SOCKET_IFNAME}"
    -e "NCCL_IB_HCA=${ib_hca}"
    -e "NCCL_IB_GID_INDEX=${ib_gid}"
    -e "PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True"
  )
  # Profile-owned env/mount extras (arrays EXTRA_ENV / EXTRA_MOUNTS in the
  # conf). EXTRA_ENV entries are KEY=VAL and get an explicit "-e" flag each
  # (built-ins above already carry "-e"); EXTRA_MOUNTS entries are full
  # "-v src:dst[:opts]" tokens. Unset => no extras (unchanged behavior).
  if [[ -n "${EXTRA_ENV+x}" ]]; then
    local _kv
    for _kv in "${EXTRA_ENV[@]}"; do DOCKER_ENV_EXTRA+=(-e "$_kv"); done
  fi
  DOCKER_MOUNTS=(-v "${BODY}:/model:ro")
  [[ -n "${DRAF:-}" ]] && DOCKER_MOUNTS+=(-v "${DRAF}:/drafter:ro")
  [[ -n "${EXTRA_MOUNTS+x}" ]] && DOCKER_MOUNTS+=("${EXTRA_MOUNTS[@]}")
  export DOCKER_ENV_EXTRA DOCKER_MOUNTS
}

# =====================================================================
# Compose lane (the only launch lane)
# ---------------------------------------------------------------------
# Every cluster profile declares LAUNCH_STYLE="compose". cluster-up renders
# the compose file per launch from the SAME profile data via
# build_vllm_args/build_docker_env, so the container spec is fully
# data-driven (no separate docker-run path to keep in sync). Services:
# worker -> cluster-node1, head -> cluster-node0; the owners run
# `up -d worker` (node1) then `up -d head` (node0). The container_name pin
# keeps cluster-down/status/smoke unchanged.
# The image manifest gate (IMG_SHA256) still applies before launch.
# =====================================================================
_yaml_dq(){ # double-quoted YAML scalar (escapes backslash, double quote, $)
  # Compose interpolates the whole file, so a literal '$' must be emitted as
  # '$$' or it is substituted (to empty) before the container ever sees it.
  # This matters for CMD_WRAPPER preludes that use shell variables.
  local s="$1"
  s="${s//\\/\\\\}"
  s="${s//\"/\\\"}"
  s="${s//'$'/'$$'}"
  printf '"%s"' "$s"
}

_compose_service(){ # <service> <rank> -> emits one service block to stdout
  local svc="$1" rank="$2"
  local -a ARGS ENV MNT
  local i tok v entry="${ENTRY:-}"
  [[ -z "$entry" ]] && entry="vllm"
  build_vllm_args "$rank"; ARGS=( "${VLLM_ARGS[@]}" )
  # DOCKER_ENV_EXTRA mixes "pair" form (-e then K=V) with "token" form
  # (-e K=V in one element from EXTRA_ENV/EXTRA_MOUNTS); accept both.
  build_docker_env "$rank"
  ENV=( "${DOCKER_ENV_EXTRA[@]}" ); MNT=( "${DOCKER_MOUNTS[@]}" )

  echo "  ${svc}:"
  echo "    image: ${IMG}"
  printf '    container_name: cluster-node%s\n' "$rank"
  if [[ -n "${CMD_WRAPPER:-}" ]]; then
    # Optional per-profile startup wrapper (default-off; unset => the legacy
    # entrypoint+command below is emitted byte-for-byte unchanged). Used by the
    # vision lane, whose runtime support (ViT/Aligner encoder + hotfix patchers)
    # must run INSIDE the container before vllm serve. CMD_WRAPPER is the
    # profile-owned prelude; the shared build_vllm_args argv is appended as the
    # exec line so model args stay data-driven (no per-profile arg duplication).
    local _exec="exec /usr/local/bin/vllm serve /model" _a
    for _a in "${ARGS[@]}"; do _exec+=" $(printf '%q' "$_a")"; done
    echo '    entrypoint: []'
    echo '    command:'
    echo '      - "bash"'
    echo '      - "-lc"'
    printf '      - %s\n' "$(_yaml_dq "${CMD_WRAPPER}; ${_exec}")"
  else
    printf '    entrypoint: [%s]\n' "$entry"
    echo '    command:'
    for a in "serve" "/model" "${ARGS[@]}"; do
      printf '      - %s\n' "$(_yaml_dq "$a")"
    done
  fi
  echo '    environment:'
  i=0
  while (( i < ${#ENV[@]} )); do
    tok="${ENV[i]}"
    if [[ "$tok" == "-e" ]]; then
      v="${ENV[$((i+1))]}"; (( i += 2 ))
    elif [[ "$tok" == "-e "* ]]; then
      v="${tok#-e }"; (( i += 1 ))
    else
      v=""; (( i += 1 ))
    fi
    printf '      %s: %s\n' "${v%%=*}" "$(_yaml_dq "${v#*=}")"
  done
  echo '    volumes:'
  i=0
  while (( i < ${#MNT[@]} )); do
    tok="${MNT[i]}"
    if [[ "$tok" == "-v" ]]; then
      v="${MNT[$((i+1))]}"; (( i += 2 ))
    elif [[ "$tok" == "-v "* ]]; then
      v="${tok#-v }"; (( i += 1 ))
    else
      v=""; (( i += 1 ))
    fi
    printf '      - %s\n' "$(_yaml_dq "$v")"
  done
  echo '    network_mode: host'
  echo '    ipc: host'
  # Profile-owned seccomp/apparmor policy (array SECURITY_OPT; unset => no-op,
  # byte-identical render). Needed e.g. by deepseek-nvfp4: the Docker default
  # seccomp profile blocks io_uring (EPERM), which the b12x checkpoint
  # loader's bounce path requires (upstream eugr launch-cluster.sh hides this
  # by running --privileged).
  if [[ -n "${SECURITY_OPT+x}" ]]; then
    local _so
    echo '    security_opt:'
    for _so in "${SECURITY_OPT[@]}"; do echo "      - ${_so}"; done
  fi
  printf '    shm_size: %s\n' "${SHM_SIZE:-16g}"
  echo '    devices:'
  echo '      - /dev/infiniband'
  echo '    cap_add:'
  echo '      - IPC_LOCK'
  # Profile-owned extra caps (array CAP_ADD in the conf; unset => unchanged).
  if [[ -n "${CAP_ADD+x}" ]]; then
    local _cap
    for _cap in "${CAP_ADD[@]}"; do echo "      - ${_cap}"; done
  fi
  echo '    ulimits:'
  echo '      memlock: {soft: -1, hard: -1}'
  echo '      stack: {soft: 67108864, hard: 67108864}'
  # Profile-owned extra ulimits (array ULIMITS, "NAME=VALUE" in the conf;
  # unset => unchanged). e.g. ULIMITS=(nofile=1048576) for the PLE mmap shards.
  if [[ -n "${ULIMITS+x}" ]]; then
    local _ul _ulname _ulval
    for _ul in "${ULIMITS[@]}"; do
      _ulname="${_ul%%=*}"; _ulval="${_ul#*=}"
      printf '      %s: {soft: %s, hard: %s}\n' "${_ulname}" "${_ulval}" "${_ulval}"
    done
  fi
  echo '    deploy:'
  echo '      resources:'
  echo '        reservations:'
  echo '          devices:'
  echo '            - driver: nvidia'
  echo '              count: all'
  echo '              capabilities: [gpu]'
}

render_tp2_compose(){ # <outfile> — single file, worker + head services
  local out="$1"
  {
    printf 'name: tp2-%s\n' "${PROFILE}"
    echo 'services:'
    _compose_service worker 1
    _compose_service head 0
  } > "$out"
  chmod 600 "$out"
}

# =====================================================================
# inspect_profile <id> — dry-run resolver: prints SANITIZED resolved
# profile values. NEVER prints API keys or sudo passwords.
# =====================================================================
inspect_profile(){
  local id="$1"
  load_profile "$id"
  echo "profile:  ${PROFILE}$([[ "${PROFILE_PLACEHOLDER}" == "true" ]] && echo " (placeholder)")"
  echo "display:  ${DISPLAY_NAME:-<unset>}"
  echo "image:    ${IMG:-<unresolved>}"
  echo "engine:   ${ENGINE:-vllm}"
  echo "stack:    ${STACK_DIR:-<none: temporary render>}"
  echo "compose:  ${COMPOSE_FILE:-<temporary>}"
  if [[ "${PROFILE_PLACEHOLDER}" == "true" ]]; then
    echo "status:   not deployed (placeholder)"
    echo "model:    <none>"
    echo "drafter:  <none>"
    echo "note:     fails safe; no image/model resolution, no container start"
    return 0
  fi
  echo "body:     ${BODY}"
  echo "drafter:  ${DRAF:-<none>}"
  echo "args:     maxlen=${MAXLEN:-?} numseq=${NUMSEQ:-?} batched=${BATCHED:-?} gmu=${GMU:-?}"
  echo "kv:       ${KV_DTYPE:-fp8_e4m3}  attn: ${ATTN_BACKEND:-auto}  linear: ${LINEAR_BACKEND:-auto}  moe: ${MOE_BACKEND:-auto}"
  echo "quant:    ${QUANTIZATION:-<default: compressed-tensors>}$( [[ "${QUANTIZATION:-}" == "none" ]] && echo " (flag omitted)" || true )"
  echo "capture:  ${CUDAGRAPH_CAPTURE:-<engine default>}"
  echo "spec:     ${SPEC_METHOD:-none}$([[ -n "${DRAF:-}" && -n "${SPEC_METHOD:-}" && "${SPEC_METHOD}" != "none" ]] && echo " n=${NSPEC:-?} (model=/drafter)")$([[ -n "${SPEC_CONFIG:-}" ]] && echo " (SPEC_CONFIG override)")"
  echo "graph:    ${GRAPH_MODE:-FULL_AND_PIECEWISE}"
  echo "compile:  ${COMPILATION_JSON:-<template>}"
  echo "caps:     cap_add=[${CAP_ADD[*]:-}] ulimits=[${ULIMITS[*]:-}] security=[${SECURITY_OPT[*]:-}]"
  echo "prefill:  chunked=${ENABLE_CHUNKED_PREFILL:-true} prefix_cache=${ENABLE_PREFIX_CACHING:-false}"
  echo "revision: $(cat "${BODY}/.hf_revision" 2>/dev/null || echo '<none>')"
  echo "parsers:  reasoning=${REASONING_PARSER:-none} tool=${TOOL_CALL_PARSER:-none} autotool=${ENABLE_AUTO_TOOL_CHOICE:-false}"
  echo "extras:   args=$([[ -n "${EXTRA_ARGS+x}" ]] && echo "${#EXTRA_ARGS[@]}" || echo 0) env=$([[ -n "${EXTRA_ENV+x}" ]] && echo "${#EXTRA_ENV[@]}" || echo 0) mounts=$([[ -n "${EXTRA_MOUNTS+x}" ]] && echo "${#EXTRA_MOUNTS[@]}" || echo 0)"
  echo "auth:     $([[ -n "${VLLM_API_KEY:-}" && "${VLLM_API_KEY}" != "EMPTY" ]] && echo "bearer (rank0)" || echo "disabled")"
}

# =====================================================================
# verify_model_checksum <model_dir> [n]
#   Quick integrity gate after model sync. Reads SHA256SUMS in <dir>,
#   spot-checks n lines (default 8; 0 = full verification).
#   deterministic: picks first, last, and evenly-spaced lines.
#   A Hugging Face snapshot has no SHA256SUMS; for those (an index with a
#   weight_map) it falls back to a size/count check: every shard named by the
#   index exists, is non-empty, and their total matches the index's
#   total_size within the per-file header slack. That catches a truncated
#   download, a missing or zero-byte shard and a wrong revision in ~1 s;
#   bit-level corruption still needs --full plus a SHA256SUMS.
#   Returns 0 on pass, 1 on any mismatch.
# =====================================================================
_SNAPSHOT_CHECK_PY='import json,os,sys
d=sys.argv[1]
idx=os.path.join(d,"model.safetensors.index.json")
if not os.path.isfile(idx):
    print("SKIP: no SHA256SUMS and no model.safetensors.index.json: %s"%d); sys.exit(0)
try:
    j=json.load(open(idx))
except Exception as e:
    print("FAIL: %s — cannot read model.safetensors.index.json: %s"%(d,e)); sys.exit(1)
shards=sorted(set((j.get("weight_map") or {}).values()))
if not shards:
    print("SKIP: %s — index has no weight_map"%d); sys.exit(0)
total=(j.get("metadata") or {}).get("total_size")
missing=[]; ssum=0
for s in shards:
    p=os.path.join(d,s)
    if not os.path.isfile(p):
        missing.append(s); continue
    sz=os.path.getsize(p)
    if sz<=0:
        missing.append(s+" (0 bytes)"); continue
    ssum+=sz
if missing:
    print("FAIL: %s — %d/%d shards missing or empty: %s"%(d,len(missing),len(shards),", ".join(missing[:3]))); sys.exit(1)
if total:
    slack=max(64*1024*1024, len(shards)*4*1024*1024)
    # A pack whose index total_size is a few hundred bytes above the shard files is
    # metadata drift, not a truncation (measured: dealignai Qwen3.8-Flash-Next
    # ABLITERATED-NVFP4, 473 B over 135 GB, every shard byte-identical to the Hub).
    # Keep the lower bound tight (1 MiB) so a real truncation still fails, and say
    # so in the PASS line when it fires.
    note=""
    short=total-ssum
    if short > 1024*1024:
        print("FAIL: %s — %d shards total %d B < index total_size %d B (short by %d B: truncated?)"%(d,len(shards),ssum,total,short)); sys.exit(1)
    if 0 < short <= 1024*1024:
        note=" [index total_size %d B above the shards: metadata drift]"%(short)
    if ssum > total + slack:
        print("FAIL: %s — %d shards total %d B exceeds index total_size %d B + %d (wrong revision?)"%(d,len(shards),ssum,total,slack)); sys.exit(1)
else:
    note=""
print("PASS: %s — %d shards, %d B (index total_size %s)%s"%(d,len(shards),ssum,total if total else "n/a",note))
sys.exit(0)'

verify_model_checksum(){
  local dir="$1" n="${2:-8}"
  local sums="${dir}/SHA256SUMS"
  if [[ ! -d "$dir" ]]; then
    echo "WARN: model dir missing: $dir (skip checksum)" >&2
    return 0
  fi
  if [[ ! -f "$sums" ]]; then
    if [[ -f "${dir}/model.safetensors.index.json" ]]; then
      local rc=0
      printf '%s\n' "${_SNAPSHOT_CHECK_PY}" | python3 - "$dir" || rc=$?
      return "${rc}"
    fi
    echo "WARN: SHA256SUMS not found: $dir (skip checksum)" >&2
    return 0
  fi
  local total k subset count ok=1
  total=$(wc -l < "$sums")
  subset=$(mktemp)
  if (( n == 0 || total <= n )); then
    cp "$sums" "$subset"
  else
    k=$(( (total - 1) / (n - 1) ))
    awk -v k="$k" -v t="$total" 'NR==1||NR==t||(NR-1)%k==0' "$sums" > "$subset"
  fi
  count=$(wc -l < "$subset")
  echo "CHECK: $dir — spot-check $count/$total shards" >&2
  (cd "$dir" && sha256sum -c "$subset" --quiet) 2>/dev/null || ok=0
  rm -f "$subset"
  if (( ok )); then
    echo "PASS: $dir — $count checksums OK"
    return 0
  else
    echo "FAIL: $dir — checksum mismatch (full check: cd $dir && sha256sum -c SHA256SUMS)" >&2
    return 1
  fi
}

# ---- remote execution on Node1 (headless worker) over interconnect ssh ----
n1(){  # runs a script's body on Node1 via ssh; args: [bash -c '...']
  local sshcmd=(
    ssh -o BatchMode=yes -o StrictHostKeyChecking=no \
       -i "${NODE1_SSH_KEY}" "${NODE1_SSH_USER}@${NODE1_IP}"
  )
  "${sshcmd[@]}" "$@"
}

# =====================================================================
# Per-profile image digest gate (opt-in via IMG_SHA256=sha256:<digest>)
# ---------------------------------------------------------------------
# Profiles that pin a registry manifest (deepseek mainline, later the
# vision lane) set IMG_SHA256; 27b/35b leave it empty and skip.
# node0 uses the classic image store, node1 the containerd image store —
# .Id semantics differ (config vs manifest digest), so the gate compares
# .RepoDigests (manifest digest) identically on both nodes. Fails fast
# before any container is launched when a node lacks the pinned manifest.
# =====================================================================
verify_profile_image_gate(){
  [[ -z "${IMG_SHA256:-}" ]] && return 0
  local expected="${IMG_SHA256#sha256:}"
  # Optional per-node pin for node1: a CX7-transferred image (docker save |
  # ssh | docker load) is re-manifested by node1's containerd store, so its
  # RepoDigest digest legitimately differs from node0's registry-manifest
  # digest even though the CONTENT is byte-identical (proven by identical
  # .RootFS.Layers + .Config hashes). Unset => both nodes must carry the
  # single pinned digest (unchanged behaviour for every other profile).
  local expected_n1="${IMG_SHA256_NODE1:-${IMG_SHA256}}"
  expected_n1="${expected_n1#sha256:}"
  local fmt dig_script d0 d1 ok=1

  fmt='{{range .RepoDigests}}{{println .}}{{end}}'
  dig_script="$(mktemp)"

  d0="$(sdk docker image inspect "${IMG}" --format "${fmt}" 2>/dev/null || true)"
  if [[ "${d0}" != *"sha256:${expected}"* ]]; then
    echo "ERROR: Node0 image '${IMG}' lacks pinned manifest sha256:${expected}" >&2
    printf '  %s\n' "${d0:-<no local image — run: docker pull ${IMG}>}" >&2
    ok=0
  fi

  {
    printf 'export SUDO_PASS=%q\n' "$(sudo_pass)"
    printf 'echo "$SUDO_PASS" | sudo -S docker image inspect "%s" --format "%s" 2>/dev/null || true\n' \
      "${IMG}" '{{range .RepoDigests}}{{println .}}{{end}}'
  } > "${dig_script}"
  chmod 600 "${dig_script}"
  d1="$(n1 bash -s < "${dig_script}" 2>/dev/null || true)"
  rm -f -- "${dig_script}"
  if [[ "${d1}" != *"sha256:${expected_n1}"* ]]; then
    echo "ERROR: Node1 image '${IMG}' lacks pinned manifest sha256:${expected_n1}" >&2
    printf '  %s\n' "${d1:-<no local image — transfer/save-load or docker pull ${IMG}>}" >&2
    ok=0
  fi

  if (( ok )); then
    echo "PASS: image gate sha256:${expected} on both nodes (${IMG})"
    return 0
  fi
  return 1
}

# ---- remote checksum spot-check (pipes subset via stdin to Node1) ----
_verify_remote_checksum(){
  local dir="$1" n="$2"
  local sums="${dir}/SHA256SUMS"
  if [[ ! -f "$sums" ]]; then
    if [[ -f "${dir}/model.safetensors.index.json" ]]; then
      printf '%s\n' "${_SNAPSHOT_CHECK_PY}" | n1 python3 - "'${dir}'"
      return $?
    fi
    echo "WARN: SHA256SUMS not found on Node1: $dir (skip)" >&2
    return 0
  fi
  local total k rc=0
  total=$(wc -l < "$sums")
  echo "CHECK: Node1:$dir — verifying shards..." >&2
  if (( n == 0 || total <= n )); then
    cat "$sums" | n1 "cd '$dir' && sha256sum -c - --quiet" 2>/dev/null || rc=$?
  else
    k=$(( (total - 1) / (n - 1) ))
    awk -v k="$k" -v t="$total" 'NR==1||NR==t||(NR-1)%k==0' "$sums" | \
      n1 "cd '$dir' && sha256sum -c - --quiet" 2>/dev/null || rc=$?
  fi
  if (( rc == 0 )); then
    echo "PASS: Node1:$dir — checksums OK"
  else
    echo "FAIL: Node1:$dir — checksum mismatch" >&2
  fi
  return $rc
}

# =====================================================================
# FlashInfer autotune cache reset (TP2) — REQUIRED before every boot
# ---------------------------------------------------------------------
# Both ranks run the SAME collective FlashInfer autotune sequence, whose
# per-tactic timings are averaged with a dist.all_reduce over the tune
# process group, so every rank MUST profile the same tactic set.
#
# The on-disk cache cannot be shared across ranks:
#   * the persisted file_key embeds rank-local fields — MoERunner's
#     get_cache_key_extras carries tp_rank / ep_rank / cluster_rank;
#   * vLLM warmup only WRITES the cache on the leader (world rank 0:
#     `if is_leader: tuner.save_configs(...)`) and then broadcasts that
#     leader-authored file to every rank.
# A follower loading the leader's file computes rank-local keys that can
# never match those entries, so it profiles tactics the leader skips; the
# per-tactic all_reduce then desyncs and the boot deadlocks (rank0 spins
# at high GPU / low power, rank1 sits idle, /health never ready).
# Verified live 2026-09-19: a leader-cached boot reproduced the hang.
#
# So the cache is reset on BOTH nodes before launch — two cold ranks tune
# in lockstep. Equality is NOT sufficient: two identical files are still
# leader-keyed and unusable by the follower.
#
# AUTOTUNE_CACHE_POLICY:
#   clear (default) reset both nodes before launch
#   off             skip (diagnostics only)
# =====================================================================
# Fallback cache path (relative to $HOME) for a profile that does NOT declare
# AUTOTUNE_CACHE_REL. Every current cluster profile declares its own per-lane
# root (~/.cache/vllm-<profile>[-cluster]), so this legacy value is only a
# safety net and matches no live lane.
_AUTOTUNE_CACHE_REL=".cache/huggingface/vllm-cache/flashinfer_autotune_cache"

_autotune_cache_rel(){ echo "${AUTOTUNE_CACHE_REL:-${_AUTOTUNE_CACHE_REL}}"; }

_autotune_clear_local(){
  local dir="${HOME}/$(_autotune_cache_rel)"
  # Create the parent as US before any container runs. Otherwise Docker
  # auto-creates the bind-mount source as root, the container writes the cache
  # dir as root inside it, and we can no longer rename the child out of a
  # root-owned parent (the standard lanes' parent is pre-existing/eye-owned).
  mkdir -p "${dir%/*}" 2>/dev/null || true
  [[ -e "$dir" ]] && mv "$dir" "${dir}.cleared-$(date +%Y%m%d-%H%M%S)" 2>/dev/null || true
}

_autotune_clear_remote(){
  local rel; rel="$(_autotune_cache_rel)"
  n1 "d=\"\$HOME/${rel}\"; mkdir -p \"\${d%/*}\" 2>/dev/null || true; if [ -e \"\$d\" ]; then mv \"\$d\" \"\${d}.cleared-\$(date +%Y%m%d-%H%M%S)\" 2>/dev/null || true; fi; exit 0"
}

ensure_autotune_cache_reset(){
  case "${AUTOTUNE_CACHE_POLICY:-clear}" in
    off)
      echo "INFO: autotune cache reset skipped (AUTOTUNE_CACHE_POLICY=off)"
      return 0 ;;
    *)
      echo "INFO: resetting FlashInfer autotune cache on both nodes (rank-keyed; reuse is unsafe)"
      _autotune_clear_local
      _autotune_clear_remote ;;
  esac
}

# Common validation: profiles exist on both nodes, ssh reachable
node_up(){
  local _v="${VERIFY_SHARDS:-8}"
  echo "INFO: NODE0=$(hostname) NODE1=${NODE1_SSH_USER}@${NODE1_IP}"
  [[ -d "$BODY" ]] || die "missing body model: $BODY"
  if [[ -n "${DRAF:-}" ]]; then
    [[ -d "$DRAF" ]] || die "missing drafter: $DRAF"
  fi
  # --- Node0 model checksum spot-check (VERIFY_SHARDS=0 to skip) ---
  if (( _v > 0 )); then
    verify_model_checksum "$BODY" "$_v" || die "Node0 body model checksum FAILED: $BODY"
    if [[ -n "${DRAF:-}" ]]; then
      verify_model_checksum "$DRAF" "$_v" || die "Node0 drafter model checksum FAILED: $DRAF"
    fi
  fi
  if ! n1 true; then
    echo "ERROR: cannot reach Node1 via ssh (${NODE1_SSH_USER}@${NODE1_IP} key ${NODE1_SSH_KEY})" >&2
    exit 1
  fi
  echo "INFO: ssh to Node1 OK"
  # --- Node1 model checksum spot-check ---
  if (( _v > 0 )); then
    _verify_remote_checksum "$BODY" "$_v" || die "Node1 body model checksum FAILED: $BODY"
    if [[ -n "${DRAF:-}" ]]; then
      _verify_remote_checksum "$DRAF" "$_v" || die "Node1 drafter model checksum FAILED: $DRAF"
    fi
  fi
}

die(){ echo "ERROR: $*" >&2; exit 1; }
