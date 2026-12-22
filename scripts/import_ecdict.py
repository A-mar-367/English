"""
可选词典扩容脚本：从开源 ECDICT (ecdict.csv) 批量幂等导入常用英文词条到 dict_entries 表。

使用示例（先激活 backend/.venv，再在仓库根目录运行）：
  python scripts/import_ecdict.py --csv ./ecdict.csv --tags cet4,cet6,ky,ielts --limit 10000 --dry-run
  python scripts/import_ecdict.py --csv ./ecdict.csv --tags cet4,cet6,ky,ielts --limit 10000
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import re
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from sqlalchemy import select  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import DictEntry  # noqa: E402

WORD_RE = re.compile(r"^[a-z]{2,32}$")


def clean_translation(raw: str) -> str:
    if not raw:
        return ""
    parts = [line.strip() for line in raw.replace("\\n", "\n").splitlines() if line.strip()]
    return "；".join(parts[:3])[:300]


def format_phonetic(raw: str) -> str:
    val = (raw or "").strip().strip("/")
    return f"/{val}/" if val else ""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="将开源 ECDICT CSV 常用词批量幂等导入 dict_entries 表")
    parser.add_argument("--csv", required=True, help="ECDICT CSV 文件路径（需含 word/phonetic/translation/tag 列）")
    parser.add_argument(
        "--tags",
        default="zk,gk,cet4,cet6,ky,ielts,toefl",
        help="保留的考试标签（英文逗号分隔；传空字符串表示不按标签过滤）",
    )
    parser.add_argument("--limit", type=int, default=15000, help="最多导入的新词数量（默认 15000）")
    parser.add_argument("--dry-run", action="store_true", help="仅统计将导入的词数，不写入数据库")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    csv_path = Path(args.csv)
    if not csv_path.is_file():
        print(f"错误：找不到 CSV 文件 -> {csv_path}", file=sys.stderr)
        return 1

    wanted_tags = {t.strip().lower() for t in args.tags.split(",") if t.strip()}
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        existing = set(db.scalars(select(DictEntry.word)).all())
        to_insert: list[DictEntry] = []

        with csv_path.open("r", encoding="utf-8-sig", newline="") as fp:
            reader = csv.DictReader(fp)
            for row in reader:
                word = (row.get("word") or "").strip().lower()
                if not WORD_RE.match(word) or word in existing:
                    continue
                row_tags = {t.strip().lower() for t in (row.get("tag") or "").split() if t.strip()}
                if wanted_tags and not (row_tags & wanted_tags):
                    continue
                meaning = clean_translation(row.get("translation") or "")
                if not meaning:
                    continue
                phonetic = format_phonetic(row.get("phonetic") or "")
                existing.add(word)
                to_insert.append(
                    DictEntry(
                        word=word,
                        phonetic_uk=phonetic,
                        phonetic_us=phonetic,
                        meaning_zh=meaning,
                        source="ecdict",
                    )
                )
                if len(to_insert) >= args.limit:
                    break

        print(f"扫描完成：目标数据库={engine.dialect.name}，待新增词条={len(to_insert)}（dry_run={args.dry_run}）")
        if args.dry_run or not to_insert:
            return 0

        batch_size = 1000
        for idx in range(0, len(to_insert), batch_size):
            db.add_all(to_insert[idx : idx + batch_size])
            db.commit()
        print(f"导入成功：已向 dict_entries 新增 {len(to_insert)} 条词典记录。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
