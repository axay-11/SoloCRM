#!/bin/sh
# Server side of the GitHub Actions deploy. Installed on the server as
# /usr/local/bin/solocrm-deploy and run automatically when the deploy key connects
# (it is that key's forced command, so the key cannot do anything else).
#
# It updates the code from GitHub and rebuilds ONLY the app container. It never touches:
#   - the database container or its volume (no "down", no "-v", --no-deps)
#   - /opt/solocrm/.env (not in git; git only overwrites files it tracks)
set -eu

APP_DIR=/opt/solocrm
BRANCH=main
cd "$APP_DIR"

exec 9>/var/lock/solocrm-deploy.lock
flock -n 9 || { echo "Another deploy is already running."; exit 1; }

git fetch --quiet origin "$BRANCH"
current=$(git rev-parse --short HEAD 2>/dev/null || echo "none")
target=$(git rev-parse --short "origin/$BRANCH")

# Exactly two commands are accepted; anything else is refused rather than guessed at.
case "${SSH_ORIGINAL_COMMAND:-}" in
    deploy) ;;
    status)
        echo "deployed: $current   latest on GitHub: $target"
        docker compose ps --format '{{.Name}}: {{.Status}}'
        exit 0
        ;;
    *)
        echo "Refused: this key can only run 'deploy' or 'status'."
        exit 2
        ;;
esac

env_before=$(sha256sum .env)
echo "Deploying $target (was $current)"
git reset --hard --quiet "origin/$BRANCH"

# If the build fails, the script stops here and the running app is left as it is.
docker compose build app
docker compose up -d --no-deps app

port=$(sed -n 's/^SOLOCRM_PORT=//p' .env)
i=0
until curl -fsS -o /dev/null "http://127.0.0.1:${port:-8010}/health"; do
    i=$((i + 1))
    if [ "$i" -ge 30 ]; then
        echo "The app did not become healthy. Recent log:"
        docker compose logs --tail 40 app
        exit 1
    fi
    sleep 2
done

[ "$env_before" = "$(sha256sum .env)" ] || { echo ".env changed during deploy!"; exit 1; }
# Remove only this project's superseded images.
docker image prune -f --filter label=com.docker.compose.project=solocrm >/dev/null
echo "Deployed $target. App is healthy; database and .env untouched."
