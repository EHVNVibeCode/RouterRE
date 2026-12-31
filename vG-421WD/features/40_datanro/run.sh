#!/bin/sh
# Scheduled DataNRO job (runs at 06:00, 14:00, 22:00 via crond):
# 1. Check latest release at datanro-headless-client (datanro + datanro.json)
# 2. Loop through 4 icon parts (id % 4 == part - 1):
#    a. Clean /data/storage/DataNRO
#    b. Download & extract existing data_part<N>.tar.gz.enc from release "data" (if present)
#    c. Run datanro (part 1: full JSON/Resources/Map/Mob + icons 1/4; parts 2..4: --icons-only)
#    d. Compress (tar.gz) & encrypt (AES-256-CBC + PBKDF2) -> /tmp/data_part<N>.tar.gz.enc
#    e. Replace asset data_part<N>.tar.gz.enc on GitHub Release tag "data"
#    f. Clean /tmp archive & /data/storage/DataNRO before next part
# 3. If all parts uploaded OK: fire repository_dispatch (deploy-pages) for deploy.yml

export PATH="/userfs/bin:/usr/sbin:/usr/bin:/sbin:/bin"

# Secrets and deploy settings live OUTSIDE this feature directory (chmod 600):
#   /data/datanro.conf   (override with DATANRO_CONF; see datanro.conf.example)
# This keeps ENC_KEY and the GitHub token out of git.
CONF_FILE="${DATANRO_CONF:-/data/datanro.conf}"

# Defaults for non-secret settings; CONF_FILE overrides any of them.
REPO="ElectroHeavenVN/DataNRO"
CLIENT_TAG="datanro-headless-client"
DATA_TAG="data"
ICON_PARTS=4
DISPATCH_EVENT="deploy-pages"
ENC_KEY=""
GITHUB_TOKEN=""
TOKEN_FILE="/data/datanro.token"

BIN_DIR="/data/storage2"
BIN_PATH="$BIN_DIR/datanro"
CONFIG_PATH="$BIN_DIR/config.json"
DATA_DIR="/data/storage/DataNRO"

FEATURE_DIR="/data/features/40_datanro"
CA_CERT="/data/cacert.pem"
LOG="/data/datanro_cron.log"

LOCKDIR="/tmp/datanro_job.lock"
TMP_META="/tmp/datanro_meta.json"
TMP_REL="/tmp/datanro_release.json"
TMP_ARCHIVE=""

CURL="/userfs/bin/curl"
[ -x "$CURL" ] || CURL="curl"

[ -f "$CONF_FILE" ] && . "$CONF_FILE"

log() {
    echo "[40_datanro] $(date) $*" >> "$LOG"
}

if [ -z "$ENC_KEY" ]; then
    log "error: ENC_KEY not set in $CONF_FILE (see datanro.conf.example)"
    exit 1
fi

cleanup() {
    [ -n "$TMP_ARCHIVE" ] && rm -f "$TMP_ARCHIVE"
    rm -f "$TMP_META" "$TMP_REL" "${BIN_PATH}.new"
    rm -rf "$LOCKDIR"
}

if ! mkdir "$LOCKDIR" 2>/dev/null; then
    old_pid=$(cat "$LOCKDIR/pid" 2>/dev/null)
    if [ -n "$old_pid" ] && kill -0 "$old_pid" 2>/dev/null; then
        log "skip: another job is already running (pid=$old_pid)"
        exit 0
    fi
    log "warn: removing stale lock (pid=${old_pid:-unknown})"
    rm -rf "$LOCKDIR"
    mkdir "$LOCKDIR" 2>/dev/null || exit 0
fi
echo $$ > "$LOCKDIR/pid"
trap cleanup EXIT INT TERM
trap "" HUP

# Keep log file reasonably small (~256 KB max)
if [ -f "$LOG" ]; then
    lsize=$(wc -c < "$LOG" 2>/dev/null | sed 's/[^0-9]//g')
    if [ -n "$lsize" ] && [ "$lsize" -gt 262144 ]; then
        tail -n 300 "$LOG" > "${LOG}.tmp" && mv -f "${LOG}.tmp" "$LOG"
    fi
fi

log "=== job started (${ICON_PARTS}-part mode) ==="

sha256_file() {
    openssl dgst -sha256 "$1" 2>/dev/null | awk '{print $NF}'
}

update_client() {
    meta_url="https://github.com/$REPO/releases/download/$CLIENT_TAG/datanro.json"
    bin_url="https://github.com/$REPO/releases/download/$CLIENT_TAG/datanro"

    if ! "$CURL" -fsSL --cacert "$CA_CERT" -m 20 -o "$TMP_META" "$meta_url"; then
        log "warn: failed to fetch datanro.json, keeping existing binary"
        return 0
    fi

    remote_sha=$(sed -n 's/.*"sha256"[[:space:]]*:[[:space:]]*"\([0-9a-fA-F]*\)".*/\1/p' "$TMP_META" | head -n 1)
    remote_time=$(sed -n 's/.*"build_time_utc"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$TMP_META" | head -n 1)

    if [ -z "$remote_sha" ]; then
        log "warn: could not parse sha256 from datanro.json"
        return 0
    fi

    local_sha=""
    [ -f "$BIN_PATH" ] && local_sha=$(sha256_file "$BIN_PATH")

    if [ "$local_sha" = "$remote_sha" ]; then
        log "client up-to-date (sha256=${remote_sha}, build=${remote_time})"
        return 0
    fi

    log "new client found: local=${local_sha:-none} remote=${remote_sha} build=${remote_time}"
    if ! "$CURL" -fsSL --cacert "$CA_CERT" -m 120 -o "${BIN_PATH}.new" "$bin_url"; then
        log "error: failed to download new datanro binary"
        rm -f "${BIN_PATH}.new"
        return 1
    fi

    new_sha=$(sha256_file "${BIN_PATH}.new")
    if [ "$new_sha" != "$remote_sha" ]; then
        log "error: downloaded sha256 mismatch (got=$new_sha expected=$remote_sha)"
        rm -f "${BIN_PATH}.new"
        return 1
    fi

    chmod 755 "${BIN_PATH}.new"
    mv -f "${BIN_PATH}.new" "$BIN_PATH"
    log "client updated successfully (sha256=$new_sha)"
    return 0
}

# Fetch or create GitHub Release tag "data"; sets REL_ID
ensure_data_release() {
    if [ -z "$TOKEN" ]; then
        log "error: GitHub token missing (GITHUB_TOKEN in $CONF_FILE or $TOKEN_FILE)"
        return 1
    fi
    API_BASE="https://api.github.com/repos/$REPO"

    http_code=$("$CURL" -sS --cacert "$CA_CERT" -m 20 \
        -H "Authorization: Bearer $TOKEN" \
        -H "Accept: application/vnd.github+json" \
        -H "X-GitHub-Api-Version: 2022-11-28" \
        -o "$TMP_REL" -w "%{http_code}" \
        "$API_BASE/releases/tags/$DATA_TAG")

    if [ "$http_code" = "404" ]; then
        log "release tag '$DATA_TAG' not found, creating..."
        http_code=$("$CURL" -sS --cacert "$CA_CERT" -m 20 -X POST \
            -H "Authorization: Bearer $TOKEN" \
            -H "Accept: application/vnd.github+json" \
            -H "X-GitHub-Api-Version: 2022-11-28" \
            -H "Content-Type: application/json" \
            -d "{\"tag_name\":\"$DATA_TAG\",\"name\":\"DataNRO data\",\"draft\":false,\"prerelease\":false}" \
            -o "$TMP_REL" -w "%{http_code}" \
            "$API_BASE/releases")
        if [ "$http_code" != "201" ]; then
            log "error: failed to create release '$DATA_TAG' (http=$http_code)"
            return 1
        fi
    elif [ "$http_code" != "200" ]; then
        log "error: failed to query release '$DATA_TAG' (http=$http_code)"
        return 1
    fi

    REL_ID=$(awk '
        /"assets"[[:space:]]*:/ { exit }
        /"id"[[:space:]]*:/ {
            gsub(/[^0-9]/, "", $0)
            print $0
            exit
        }
    ' "$TMP_REL")
    [ -n "$REL_ID" ] || return 1
    return 0
}

find_asset_id() {
    target="\"$1\""
    awk -v target="$target" '
        /"assets"[[:space:]]*:/ { in_assets=1; next }
        in_assets && /"id"[[:space:]]*:/ {
            id=$0; gsub(/[^0-9]/, "", id)
        }
        in_assets && /"name"[[:space:]]*:/ && index($0, target) > 0 {
            print id
            exit
        }
    ' "$TMP_REL"
}

# Trigger deploy.yml after all 4 parts have been uploaded to the "data" release
trigger_pages_deploy() {
    if [ -z "$TOKEN" ]; then
        log "warn: skipping repository_dispatch (no GitHub token)"
        return 0
    fi
    code=$("$CURL" -sS --cacert "$CA_CERT" -m 20 -X POST \
        -H "Authorization: Bearer $TOKEN" \
        -H "Accept: application/vnd.github+json" \
        -H "X-GitHub-Api-Version: 2022-11-28" \
        -H "Content-Type: application/json" \
        -d "{\"event_type\":\"$DISPATCH_EVENT\"}" \
        -o /dev/null -w "%{http_code}" \
        "https://api.github.com/repos/$REPO/dispatches")
    if [ "$code" = "204" ]; then
        log "repository_dispatch '$DISPATCH_EVENT' sent (http=$code)"
    else
        log "error: repository_dispatch '$DISPATCH_EVENT' failed (http=$code)"
    fi
    return 0
}

# Don't interfere if datanro binary is already running
if ps 2>/dev/null | grep -E '(^|[[:space:]/])datanro([[:space:]]|$)' | grep -vE 'crond|run\.sh|grep' >/dev/null 2>&1; then
    log "skip: datanro process is already running"
    exit 0
fi

update_client

if [ ! -x "$BIN_PATH" ]; then
    log "error: $BIN_PATH not found or not executable"
    exit 1
fi

TOKEN="$GITHUB_TOKEN"
if [ -z "$TOKEN" ] && [ -s "$TOKEN_FILE" ]; then
    TOKEN=$(awk '{gsub(/[\r\n \t]/, ""); printf "%s", $0}' "$TOKEN_FILE")
fi

HAS_TOKEN=0
if [ -n "$TOKEN" ]; then
    HAS_TOKEN=1
    ensure_data_release || HAS_TOKEN=0
else
    log "warn: no GitHub token ($CONF_FILE / $TOKEN_FILE), skipping release download/upload"
fi

API_BASE="https://api.github.com/repos/$REPO"
UPLOAD_BASE="https://uploads.github.com/repos/$REPO"
UPLOAD_FAILED=0

part=1
while [ "$part" -le "$ICON_PARTS" ]; do
    ASSET_NAME="data_part${part}.tar.gz.enc"
    TMP_ARCHIVE="/tmp/$ASSET_NAME"
    log "--- PART $part/$ICON_PARTS ($ASSET_NAME) ---"

    # a. Clean /data/storage/DataNRO
    rm -rf "$DATA_DIR"
    mkdir -p "$DATA_DIR"

    # b. Download & extract previous asset for this part (if available)
    if [ "$HAS_TOKEN" -eq 1 ]; then
        dl_url="https://github.com/$REPO/releases/download/$DATA_TAG/$ASSET_NAME"
        dl_code=$("$CURL" -sSL --cacert "$CA_CERT" -m 120 -o "$TMP_ARCHIVE" -w "%{http_code}" "$dl_url")
        if [ "$dl_code" = "200" ] && [ -s "$TMP_ARCHIVE" ]; then
            log "part $part: downloaded existing $ASSET_NAME, extracting..."
            if openssl enc -d -aes-256-cbc -pbkdf2 -pass pass:"$ENC_KEY" -in "$TMP_ARCHIVE" 2>>"$LOG" | tar -xzf - -C "$DATA_DIR" 2>>"$LOG"; then
                log "part $part: extracted OK"
            else
                log "warn: part $part: decrypt/extract failed, starting fresh"
                rm -rf "$DATA_DIR" && mkdir -p "$DATA_DIR"
            fi
        else
            log "part $part: no existing $ASSET_NAME (http=$dl_code), starting fresh"
        fi
        rm -f "$TMP_ARCHIVE"
    fi

    # c. Run datanro for this part
    if [ "$part" -eq 1 ]; then
        extra_flags="--icon-part $part --icon-parts $ICON_PARTS"
    else
        extra_flags="--icons-only --icon-part $part --icon-parts $ICON_PARTS"
    fi
    log "part $part: running $BIN_PATH $CONFIG_PATH $extra_flags"
    (
        cd "$BIN_DIR" || exit 1
        # shellcheck disable=SC2086
        "$BIN_PATH" "$CONFIG_PATH" $extra_flags
    ) >> "$LOG" 2>&1
    rc=$?
    log "part $part: datanro finished rc=$rc"

    # d. Compress & encrypt
    log "part $part: archiving $DATA_DIR -> $TMP_ARCHIVE"
    if ! tar -czf - -C "$DATA_DIR" . 2>>"$LOG" | openssl enc -aes-256-cbc -pbkdf2 -salt -pass pass:"$ENC_KEY" -out "$TMP_ARCHIVE" 2>>"$LOG"; then
        log "error: part $part: tar/openssl archive failed"
        UPLOAD_FAILED=1
        rm -f "$TMP_ARCHIVE"
        part=$((part + 1))
        continue
    fi
    asize=$(wc -c < "$TMP_ARCHIVE" 2>/dev/null | sed 's/[^0-9]//g')
    log "part $part: archive created ($asize bytes)"

    # e. Upload asset (replace old one with same name)
    if [ "$HAS_TOKEN" -eq 1 ]; then
        ensure_data_release
        old_id=$(find_asset_id "$ASSET_NAME")
        if [ -n "$old_id" ]; then
            del_code=$("$CURL" -sS --cacert "$CA_CERT" -m 20 -X DELETE \
                -H "Authorization: Bearer $TOKEN" \
                -H "Accept: application/vnd.github+json" \
                -H "X-GitHub-Api-Version: 2022-11-28" \
                -o /dev/null -w "%{http_code}" \
                "$API_BASE/releases/assets/$old_id")
            log "part $part: deleted old asset id=$old_id (http=$del_code)"
        fi
        up_code=$("$CURL" -sS --cacert "$CA_CERT" -m 240 -X POST \
            -H "Authorization: Bearer $TOKEN" \
            -H "Accept: application/vnd.github+json" \
            -H "X-GitHub-Api-Version: 2022-11-28" \
            -H "Content-Type: application/octet-stream" \
            --data-binary @"$TMP_ARCHIVE" \
            -o /dev/null -w "%{http_code}" \
            "$UPLOAD_BASE/releases/$REL_ID/assets?name=$ASSET_NAME")
        if [ "$up_code" = "201" ]; then
            log "part $part: upload OK ($ASSET_NAME, $asize bytes)"
        else
            log "error: part $part: upload failed (http=$up_code)"
            UPLOAD_FAILED=1
        fi
    fi

    # f. Clean up space before next part
    rm -f "$TMP_ARCHIVE"
    TMP_ARCHIVE=""
    rm -rf "$DATA_DIR"
    mkdir -p "$DATA_DIR"

    part=$((part + 1))
done

# Only trigger deploy.yml when every part was uploaded to the "data" release
if [ "$HAS_TOKEN" -eq 1 ] && [ "$UPLOAD_FAILED" -eq 0 ]; then
    trigger_pages_deploy
else
    log "warn: skipping repository_dispatch (upload incomplete or no token)"
fi

log "=== job finished (${ICON_PARTS}-part mode) ==="
exit 0
