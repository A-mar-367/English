from datetime import date, datetime, timedelta
import json
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models import (
    DictEntry,
    DictationRecord,
    DictationSession,
    ImportLog,
    User,
    WordItem,
    Wordbook,
)
from app.security import hash_password
from app.services.spelling import compute_spelling_diff

BUILTIN_DICT: list[tuple[str, str, str, str]] = [
    ("ambiguous", "/æmˈbɪɡjuəs/", "/æmˈbɪɡjuəs/", "adj. 模棱两可的；含糊不清的"),
    ("ambitious", "/æmˈbɪʃəs/", "/æmˈbɪʃəs/", "adj. 有抱负的；有野心的"),
    ("resilient", "/rɪˈzɪliənt/", "/rɪˈzɪljənt/", "adj. 有韧性的；能迅速恢复的"),
    ("resilience", "/rɪˈzɪliəns/", "/rɪˈzɪljəns/", "n. 韧性；恢复力"),
    ("resident", "/ˈrezɪdənt/", "/ˈrezɪdənt/", "n. 居民 adj. 常驻的"),
    ("pragmatic", "/præɡˈmætɪk/", "/præɡˈmætɪk/", "adj. 务实的；实用主义的"),
    ("accommodate", "/əˈkɒmədeɪt/", "/əˈkɑːmədeɪt/", "v. 容纳；适应；提供住宿"),
    ("ephemeral", "/ɪˈfemərəl/", "/ɪˈfemərəl/", "adj. 短暂的；转瞬即逝的"),
    ("unprecedented", "/ʌnˈpresɪdentɪd/", "/ʌnˈpresɪdentɪd/", "adj. 史无前例的；空前的"),
    ("conscientious", "/ˌkɒnʃiˈenʃəs/", "/ˌkɑːnʃiˈenʃəs/", "adj. 认真负责的；一丝不苟的"),
    ("deteriorate", "/dɪˈtɪəriəreɪt/", "/dɪˈtɪriəreɪt/", "v. 恶化；退化"),
    ("spontaneous", "/spɒnˈteɪniəs/", "/spɑːnˈteɪniəs/", "adj. 自发的；自然的"),
    ("indispensable", "/ˌɪndɪˈspensəbl/", "/ˌɪndɪˈspensəbl/", "adj. 不可或缺的；必需的"),
    ("comprehensive", "/ˌkɒmprɪˈhensɪv/", "/ˌkɑːmprɪˈhensɪv/", "adj. 全面的；综合的"),
    ("equivalent", "/ɪˈkwɪvələnt/", "/ɪˈkwɪvələnt/", "adj. 相等的 n. 等价物"),
    ("implement", "/ˈɪmplɪment/", "/ˈɪmplɪment/", "v. 实施；执行 n. 工具"),
    ("perseverance", "/ˌpɜːsɪˈvɪərəns/", "/ˌpɜːrsəˈvɪrəns/", "n. 毅力；坚持不懈"),
    ("fluctuate", "/ˈflʌktʃueɪt/", "/ˈflʌktʃueɪt/", "v. 波动；起伏不定"),
    ("compromise", "/ˈkɒmprəmaɪz/", "/ˈkɑːmprəmaɪz/", "n./v. 妥协；折中"),
    ("distinguish", "/dɪˈstɪŋɡwɪʃ/", "/dɪˈstɪŋɡwɪʃ/", "v. 区分；辨别"),
    ("preliminary", "/prɪˈlɪmɪnəri/", "/prɪˈlɪmɪneri/", "adj. 初步的；预备的"),
    ("perspective", "/pəˈspektɪv/", "/pərˈspektɪv/", "n. 视角；观点；透视"),
    ("inevitable", "/ɪnˈevɪtəbl/", "/ɪnˈevɪtəbl/", "adj. 不可避免的；必然的"),
    ("hypothesis", "/haɪˈpɒθəsɪs/", "/haɪˈpɑːθəsɪs/", "n. 假设；假说"),
    ("eliminate", "/ɪˈlɪmɪneɪt/", "/ɪˈlɪmɪneɪt/", "v. 消除；淘汰"),
    ("substantial", "/səbˈstænʃl/", "/səbˈstænʃl/", "adj. 大量的；实质的"),
    ("contradict", "/ˌkɒntrəˈdɪkt/", "/ˌkɑːntrəˈdɪkt/", "v. 反驳；与……矛盾"),
    ("arbitrary", "/ˈɑːbɪtrəri/", "/ˈɑːrbɪtreri/", "adj. 任意的；武断的"),
    ("vulnerable", "/ˈvʌlnərəbl/", "/ˈvʌlnərəbl/", "adj. 脆弱的；易受伤害的"),
    ("coherent", "/kəʊˈhɪərənt/", "/koʊˈhɪrənt/", "adj. 连贯的；条理清晰的"),
    ("meticulous", "/məˈtɪkjələs/", "/məˈtɪkjələs/", "adj. 一丝不苟的；极为仔细的"),
    ("scrutinize", "/ˈskruːtənaɪz/", "/ˈskruːtənaɪz/", "v. 仔细检查；审视"),
    ("alleviate", "/əˈliːvieɪt/", "/əˈliːvieɪt/", "v. 减轻；缓和"),
    ("exaggerate", "/ɪɡˈzædʒəreɪt/", "/ɪɡˈzædʒəreɪt/", "v. 夸大；夸张"),
    ("consequence", "/ˈkɒnsɪkwəns/", "/ˈkɑːnsɪkwens/", "n. 结果；后果"),
    ("maintenance", "/ˈmeɪntənəns/", "/ˈmeɪntənəns/", "n. 维护；保养"),
    ("guarantee", "/ˌɡærənˈtiː/", "/ˌɡærənˈtiː/", "v./n. 保证；担保"),
    ("embarrass", "/ɪmˈbærəs/", "/ɪmˈbærəs/", "v. 使尴尬；使窘迫"),
    ("separate", "/ˈseprət/", "/ˈseprət/", "adj. 分开的 v. 分离"),
    ("definitely", "/ˈdefɪnətli/", "/ˈdefɪnətli/", "adv. 明确地；肯定地"),
    ("occurrence", "/əˈkʌrəns/", "/əˈkɜːrəns/", "n. 发生；事件"),
    ("privilege", "/ˈprɪvəlɪdʒ/", "/ˈprɪvəlɪdʒ/", "n. 特权；荣幸"),
    ("recommend", "/ˌrekəˈmend/", "/ˌrekəˈmend/", "v. 推荐；建议"),
    ("rhythm", "/ˈrɪðəm/", "/ˈrɪðəm/", "n. 节奏；韵律"),
    ("subtle", "/ˈsʌtl/", "/ˈsʌtl/", "adj. 微妙的；精细的"),
    ("threshold", "/ˈθreʃhəʊld/", "/ˈθreʃhoʊld/", "n. 门槛；临界值"),
    ("paradigm", "/ˈpærədaɪm/", "/ˈpærədaɪm/", "n. 范式；典范"),
    ("ubiquitous", "/juːˈbɪkwɪtəs/", "/juːˈbɪkwɪtəs/", "adj. 无处不在的"),
    ("versatile", "/ˈvɜːsətaɪl/", "/ˈvɜːrsətl/", "adj. 多才多艺的；多用途的"),
    ("acquire", "/əˈkwaɪə/", "/əˈkwaɪər/", "v. 获得；习得"),
    ("adapt", "/əˈdæpt/", "/əˈdæpt/", "v. 适应；改编"),
    ("adopt", "/əˈdɒpt/", "/əˈdɑːpt/", "v. 采用；收养"),
    ("affect", "/əˈfekt/", "/əˈfekt/", "v. 影响；感动"),
    ("effect", "/ɪˈfekt/", "/ɪˈfekt/", "n. 效果；影响"),
    ("efficient", "/ɪˈfɪʃnt/", "/ɪˈfɪʃnt/", "adj. 高效的"),
    ("benefit", "/ˈbenɪfɪt/", "/ˈbenɪfɪt/", "n. 益处 v. 受益"),
    ("context", "/ˈkɒntekst/", "/ˈkɑːntekst/", "n. 语境；上下文"),
    ("evidence", "/ˈevɪdəns/", "/ˈevɪdəns/", "n. 证据；依据"),
    ("focus", "/ˈfəʊkəs/", "/ˈfoʊkəs/", "v. 集中注意力 n. 焦点"),
    ("precise", "/prɪˈsaɪs/", "/prɪˈsaɪs/", "adj. 精确的；准确的"),
    ("strategy", "/ˈstrætədʒi/", "/ˈstrætədʒi/", "n. 策略；战略"),
    ("maintain", "/meɪnˈteɪn/", "/meɪnˈteɪn/", "v. 维持；保养"),
    ("essential", "/ɪˈsenʃl/", "/ɪˈsenʃl/", "adj. 必不可少的；本质的"),
    ("memory", "/ˈmeməri/", "/ˈmeməri/", "n. 记忆；内存"),
    ("review", "/rɪˈvjuː/", "/rɪˈvjuː/", "v./n. 复习；回顾"),
    ("practice", "/ˈpræktɪs/", "/ˈpræktɪs/", "n./v. 练习；实践"),
    ("apple", "/ˈæpl/", "/ˈæpl/", "n. 苹果"),
    ("book", "/bʊk/", "/bʊk/", "n. 书 v. 预订"),
    ("hello", "/həˈləʊ/", "/həˈloʊ/", "int. 你好"),
    ("world", "/wɜːld/", "/wɜːrld/", "n. 世界"),
    ("word", "/wɜːd/", "/wɜːrd/", "n. 单词；话语"),
    ("listen", "/ˈlɪsn/", "/ˈlɪsn/", "v. 听；倾听"),
    ("read", "/riːd/", "/riːd/", "v. 阅读"),
    ("write", "/raɪt/", "/raɪt/", "v. 写；书写"),
    ("learn", "/lɜːn/", "/lɜːrn/", "v. 学习；获悉"),
]


def seed_database(db: Session) -> None:
    """幂等初始化离线词典与演示数据，确保答辩和首次启动即有真实可演示记录。"""
    existing_words = set(db.scalars(select(DictEntry.word)).all())
    for word, uk, us, zh in BUILTIN_DICT:
        if word not in existing_words:
            db.add(DictEntry(word=word, phonetic_uk=uk, phonetic_us=us, meaning_zh=zh, source="builtin"))
    db.flush()

    student = db.scalar(select(User).where(User.username == "demo_student"))
    if student is None:
        student = User(
            username="demo_student",
            display_name="李同学",
            password_hash=hash_password("123456"),
            role="user",
        )
        db.add(student)
        db.flush()

    admin = db.scalar(select(User).where(User.username == "admin"))
    if admin is None:
        admin = User(
            username="admin",
            display_name="管理员 · 曹老师",
            password_hash=hash_password("admin123"),
            role="admin",
        )
        db.add(admin)
        db.flush()

    # 若已有词单则跳过演示业务数据，避免覆盖用户真实修改
    if db.scalar(select(Wordbook.id).limit(1)) is not None:
        db.commit()
        return

    today = date.today()
    dict_map = {e.word: e for e in db.scalars(select(DictEntry)).all()}

    wb1 = Wordbook(
        user_id=student.id,
        title="专升本阅读真题纸条",
        source_type="photo",
        description="刷阅读卷随手记在草稿纸上的高频生词",
        is_public=True,
    )
    wb2 = Wordbook(
        user_id=student.id,
        title="手机备忘录 · 技术英文摘录",
        source_type="memo",
        description="看文档和文章随手敲进备忘录的词",
        is_public=False,
    )
    wb_pub1 = Wordbook(
        user_id=admin.id,
        title="广东专升本高频易拼错 10 词",
        source_type="manual",
        description="双写字母与词缀极易拼错的考场重灾区",
        is_public=True,
    )
    wb_pub2 = Wordbook(
        user_id=admin.id,
        title="经济学人精读碎片生词本",
        source_type="memo",
        description="近两周精读外刊整理的高阶表达",
        is_public=True,
    )
    db.add_all([wb1, wb2, wb_pub1, wb_pub2])
    db.flush()

    def make_word(book: Wordbook, w: str, note: str, level: int, wrong: int, correct: int, offset_days: int) -> WordItem:
        entry = dict_map.get(w)
        return WordItem(
            wordbook_id=book.id,
            user_id=book.user_id,
            word=w,
            phonetic=entry.phonetic_us if entry else "",
            meaning_zh=entry.meaning_zh if entry else "",
            user_note=note,
            mastery_level=level,
            wrong_count=wrong,
            correct_count=correct,
            next_review_at=today + timedelta(days=offset_days),
        )

    demo_items = [
        make_word(wb1, "ambiguous", "2024阅读A篇 p23", 1, 3, 1, 0),
        make_word(wb1, "accommodate", "双c双m总漏写", 0, 4, 0, -1),
        make_word(wb1, "resilient", "完形填空原词", 2, 1, 2, 0),
        make_word(wb1, "deteriorate", "环境类阅读高频", 1, 2, 1, 0),
        make_word(wb1, "indispensable", "作文替换 important", 3, 0, 3, 4),
        make_word(wb1, "conscientious", "scien 拼写易错", 1, 2, 1, 0),
        make_word(wb2, "pragmatic", "架构博客摘录", 2, 1, 2, 1),
        make_word(wb2, "implement", "代码注释常见", 4, 0, 4, 7),
        make_word(wb2, "ephemeral", "临时令牌 ephemeral token", 1, 2, 1, 0),
        make_word(wb_pub1, "occurrence", "双c双r必考", 0, 0, 0, 0),
        make_word(wb_pub1, "embarrass", "双r双s", 0, 0, 0, 0),
        make_word(wb_pub1, "guarantee", "gua 开头易漏u", 0, 0, 0, 0),
        make_word(wb_pub1, "definitely", "不是 -ately", 0, 0, 0, 0),
        make_word(wb_pub1, "privilege", "结尾是 -lege", 0, 0, 0, 0),
        make_word(wb_pub2, "ubiquitous", "AI 报道高频", 0, 0, 0, 0),
        make_word(wb_pub2, "scrutinize", "政策评论常见", 0, 0, 0, 0),
        make_word(wb_pub2, "alleviate", "alleviate pressure", 0, 0, 0, 0),
    ]
    db.add_all(demo_items)
    db.flush()

    now = datetime.now()
    s1 = DictationSession(
        user_id=student.id,
        wordbook_id=wb1.id,
        wordbook_title=wb1.title,
        mode="typing",
        total_count=6,
        correct_count=3,
        accuracy=50,
        duration_sec=94,
        created_at=now - timedelta(days=3),
    )
    s2 = DictationSession(
        user_id=student.id,
        wordbook_id=wb1.id,
        wordbook_title=wb1.title,
        mode="paper",
        total_count=6,
        correct_count=4,
        accuracy=67,
        duration_sec=112,
        created_at=now - timedelta(days=2),
    )
    s3 = DictationSession(
        user_id=student.id,
        wordbook_id=wb2.id,
        wordbook_title=wb2.title,
        mode="typing",
        total_count=3,
        correct_count=2,
        accuracy=67,
        duration_sec=46,
        created_at=now - timedelta(days=1),
    )
    db.add_all([s1, s2, s3])
    db.flush()

    def _seed_rec(session_id: int, expected: str, user_input: str, is_correct: bool) -> DictationRecord:
        _, diff_segs = compute_spelling_diff(expected, user_input)
        return DictationRecord(
            session_id=session_id,
            expected_word=expected,
            user_input=user_input,
            is_correct=is_correct,
            error_diff_json=json.dumps(diff_segs, ensure_ascii=False),
        )

    db.add_all([
        _seed_rec(s1.id, "ambiguous", "amibgous", False),
        _seed_rec(s1.id, "accommodate", "accomodate", False),
        _seed_rec(s1.id, "resilient", "resilient", True),
        _seed_rec(s1.id, "deteriorate", "deteriorat", False),
        _seed_rec(s1.id, "indispensable", "indispensable", True),
        _seed_rec(s1.id, "conscientious", "conscientious", True),
        _seed_rec(s3.id, "pragmatic", "pragmatic", True),
        _seed_rec(s3.id, "implement", "implement", True),
        _seed_rec(s3.id, "ephemeral", "ephemral", False),
    ])

    db.add_all([
        ImportLog(
            user_id=student.id,
            username=student.username,
            import_type="ocr",
            engine_name="vision-ocr-demo",
            extracted_count=6,
            matched_count=4,
            latency_ms=1120,
            status="success",
            created_at=now - timedelta(days=3),
        ),
        ImportLog(
            user_id=student.id,
            username=student.username,
            import_type="memo",
            engine_name="local-regex-parser",
            extracted_count=3,
            matched_count=3,
            latency_ms=8,
            status="success",
            created_at=now - timedelta(days=2),
        ),
    ])
    db.commit()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        seed_database(session)
    print(f"SnapDictate seed completed | db={engine.dialect.name}")
