#!/bin/sh
set -eu
REPO_ROOT=$(cd "$(dirname "$0")/.." && pwd)
HOOK_PATH=$(git -C "$REPO_ROOT" rev-parse --git-path hooks/pre-push)
case "$HOOK_PATH" in
    /*) ;;
    *) HOOK_PATH="$REPO_ROOT/$HOOK_PATH" ;;
esac
mkdir -p "$(dirname "$HOOK_PATH")"
if [ -e "$HOOK_PATH" ] && ! grep -q "camera_dev/pre_push_check.sh" "$HOOK_PATH" 2>/dev/null; then
    BACKUP="${HOOK_PATH}.bak.$(date +%Y%m%d%H%M%S)"
    cp "$HOOK_PATH" "$BACKUP"
    echo "Backed up existing pre-push hook to $BACKUP"
fi
cat > "$HOOK_PATH" <<'EOF'
#!/bin/sh
set -eu
exec sh camera_dev/pre_push_check.sh
EOF
chmod +x "$HOOK_PATH"
echo "Installed pre-push hook at $HOOK_PATH"
