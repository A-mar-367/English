#!/usr/bin/env bash
# =============================================================================
# 拾词听写（SnapDictate）PostgreSQL 数据库回滚恢复脚本
# 用法：
#   ./scripts/restore_db.sh ./backups/snapdictate_20261222_030000.sql.gz
# =============================================================================
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "用法: $0 <backup_file.sql.gz>" >&2
  exit 1
fi

BACKUP_FILE="$1"
if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "错误：备份文件不存在 -> ${BACKUP_FILE}" >&2
  exit 1
fi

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

echo "即将使用备份文件覆盖恢复数据库 ${PG_DB}：${BACKUP_FILE}"
read -r -p "请输入 YES 确认继续恢复: " CONFIRM
if [[ "${CONFIRM}" != "YES" ]]; then
  echo "已取消恢复操作。"
  exit 0
fi

echo "[$(date '+%F %T')] Restoring ${BACKUP_FILE} into ${PG_DB}..."
gunzip -c "${BACKUP_FILE}" | docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U "${PG_USER}" -d "${PG_DB}"
echo "[$(date '+%F %T')] Restore completed successfully."
