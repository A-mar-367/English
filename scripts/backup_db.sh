#!/usr/bin/env bash
# =============================================================================
# 拾词听写（SnapDictate）PostgreSQL 定时备份脚本（适用于阿里云 ECS）
# 用法：
#   chmod +x scripts/backup_db.sh
#   ./scripts/backup_db.sh
# Crontab 每日凌晨 03:00 自动执行示例：
#   0 3 * * * cd /opt/snapdictate && ./scripts/backup_db.sh >> ./backups/backup.log 2>&1
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_DIR}"

if [[ -f ".env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

PG_USER="${POSTGRES_USER:-snap}"
PG_DB="${POSTGRES_DB:-snapdictate}"
BACKUP_DIR="${BACKUP_DIR:-${PROJECT_DIR}/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/snapdictate_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

echo "[$(date '+%F %T')] Starting PostgreSQL backup for db=${PG_DB}..."
docker compose exec -T postgres pg_dump -U "${PG_USER}" -d "${PG_DB}" --clean --if-exists | gzip -9 > "${OUT_FILE}"

if [[ ! -s "${OUT_FILE}" ]]; then
  echo "[$(date '+%F %T')] ERROR: Backup file is empty: ${OUT_FILE}" >&2
  rm -f "${OUT_FILE}"
  exit 1
fi

SIZE_HUMAN="$(du -h "${OUT_FILE}" | awk '{print $1}')"
echo "[$(date '+%F %T')] Backup succeeded: ${OUT_FILE} (${SIZE_HUMAN})"

# 清理超过保留天数的历史备份
find "${BACKUP_DIR}" -type f -name 'snapdictate_*.sql.gz' -mtime +"${RETENTION_DAYS}" -delete
echo "[$(date '+%F %T')] Retention cleanup done (kept last ${RETENTION_DAYS} days)."
