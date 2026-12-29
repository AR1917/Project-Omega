#!/bin/sh
set -eu
REPO_ROOT=$(cd "$(dirname "$0")/.." && pwd)
HOOK_PATH="$REPO_ROOT/.git/hooks/pre-push"
cat > "$HOOK_PATH" <<'EOF'
#!/bin/sh
set -eu
exec sh camera_dev/pre_push_check.sh
EOF
chmod +x "$HOOK_PATH"
echo "Installed pre-push hook at $HOOK_PATH"
