#!/usr/bin/env bash
# Verify that the repo mirror (docs/space-rules.md) is byte-identical to the runtime
# copy on both GB10 nodes. The node copies are authoritative; this script is read-only.
#
# The mirror exists so the rulebook is versioned and reviewable. Any edit must be made
# in docs/space-rules.md, pushed to both nodes, and then re-checked here — a mismatch
# means an agent edited a node copy directly and the repo no longer describes reality.
#
# Usage (maintainer workstation):
#   scripts/check-space-rules.sh
# On node0 itself (where NODE1 is reachable over CX7):
#   NODE0=local scripts/check-space-rules.sh
# Overrides: NODE0, NODE1, SSH_KEY (node0 hop), NODE1_KEY (CX7 hop, resolved on node0),
#            REMOTE_PATH, SRC.
set -Eeuo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="${SRC:-$REPO_DIR/docs/space-rules.md}"
NODE0="${NODE0:-eye@192.168.23.215}"
NODE1="${NODE1:-eye@10.0.101.102}"
# Two hops, two keys: SSH_KEY connects to node0; NODE1_KEY is resolved *on node0*
# (CX7 hop) or locally when NODE0=local.
SSH_KEY="${SSH_KEY:-$HOME/.ssh/id_gb10_agent}"
NODE1_KEY="${NODE1_KEY:-~/.ssh/id_gb10_cluster}"
REMOTE_PATH="${REMOTE_PATH:-/home/eye/Downloads/gb10-workspace/space-rules.md}"

[ -r "$SRC" ] || { echo "MISSING $SRC" >&2; exit 2; }

want="$(sha256sum "$SRC" | cut -d' ' -f1)"
echo "repo   $want  $SRC"

rc=0

if [ "$NODE0" = "local" ]; then
  got0="$(sha256sum "$REMOTE_PATH" 2>/dev/null | cut -d' ' -f1 || true)"
else
  got0="$(ssh -i "$SSH_KEY" "$NODE0" "sha256sum '$REMOTE_PATH'" 2>/dev/null | cut -d' ' -f1 || true)"
fi
if [ "$got0" = "$want" ]; then echo "node0  $got0  SYNC_OK"; else echo "node0  ${got0:-unreachable}  MISMATCH"; rc=1; fi

if [ "$NODE0" = "local" ]; then
  got1="$(ssh -i "${NODE1_KEY/#\~/$HOME}" "$NODE1" "sha256sum '$REMOTE_PATH'" 2>/dev/null | cut -d' ' -f1 || true)"
else
  got1="$(ssh -i "$SSH_KEY" "$NODE0" "ssh -i $NODE1_KEY $NODE1 'sha256sum $REMOTE_PATH'" 2>/dev/null | cut -d' ' -f1 || true)"
fi
if [ "$got1" = "$want" ]; then echo "node1  $got1  SYNC_OK"; else echo "node1  ${got1:-unreachable}  MISMATCH"; rc=1; fi

exit "$rc"
