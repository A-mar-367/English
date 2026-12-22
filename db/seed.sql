-- ============================================================================
-- 拾词听写（SnapDictate）演示初始化数据脚本（PostgreSQL 幂等版）
-- 密码均采用 pbkdf2_sha256$260000 哈希：
--   demo_student -> 123456
--   admin        -> admin123
-- 注：后端首次启动时也会由 app/seed.py 自动执行同等幂等灌数（兼容 SQLite 与 PG）
-- ============================================================================

INSERT INTO dict_entries (word, phonetic_uk, phonetic_us, meaning_zh, source) VALUES
  ('ambiguous',     '/æmˈbɪɡjuəs/',     '/æmˈbɪɡjuəs/',     'adj. 模棱两可的；含糊不清的', 'builtin'),
  ('ambitious',     '/æmˈbɪʃəs/',       '/æmˈbɪʃəs/',       'adj. 有抱负的；有野心的',     'builtin'),
  ('resilient',     '/rɪˈzɪliənt/',     '/rɪˈzɪljənt/',     'adj. 有韧性的；能迅速恢复的', 'builtin'),
  ('resilience',    '/rɪˈzɪliəns/',     '/rɪˈzɪljəns/',     'n. 韧性；恢复力',             'builtin'),
  ('resident',      '/ˈrezɪdənt/',      '/ˈrezɪdənt/',      'n. 居民 adj. 常驻的',         'builtin'),
  ('pragmatic',     '/præɡˈmætɪk/',     '/præɡˈmætɪk/',     'adj. 务实的；实用主义的',     'builtin'),
  ('accommodate',   '/əˈkɒmədeɪt/',     '/əˈkɑːmədeɪt/',    'v. 容纳；适应；提供住宿',     'builtin'),
  ('ephemeral',     '/ɪˈfemərəl/',      '/ɪˈfemərəl/',      'adj. 短暂的；转瞬即逝的',     'builtin'),
  ('deteriorate',   '/dɪˈtɪəriəreɪt/',  '/dɪˈtɪriəreɪt/',   'v. 恶化；退化',               'builtin'),
  ('indispensable', '/ˌɪndɪˈspensəbl/', '/ˌɪndɪˈspensəbl/', 'adj. 不可或缺的；必需的',     'builtin'),
  ('conscientious', '/ˌkɒnʃiˈenʃəs/',   '/ˌkɑːnʃiˈenʃəs/',  'adj. 认真负责的；一丝不苟的', 'builtin'),
  ('implement',     '/ˈɪmplɪment/',     '/ˈɪmplɪment/',     'v. 实施；执行 n. 工具',       'builtin'),
  ('occurrence',    '/əˈkʌrəns/',       '/əˈkɜːrəns/',      'n. 发生；事件',               'builtin'),
  ('embarrass',     '/ɪmˈbærəs/',       '/ɪmˈbærəs/',       'v. 使尴尬；使窘迫',           'builtin'),
  ('guarantee',     '/ˌɡærənˈtiː/',     '/ˌɡærənˈtiː/',     'v./n. 保证；担保',            'builtin'),
  ('definitely',    '/ˈdefɪnətli/',     '/ˈdefɪnətli/',     'adv. 明确地；肯定地',         'builtin'),
  ('privilege',     '/ˈprɪvəlɪdʒ/',     '/ˈprɪvəlɪdʒ/',     'n. 特权；荣幸',               'builtin'),
  ('ubiquitous',    '/juːˈbɪkwɪtəs/',   '/juːˈbɪkwɪtəs/',   'adj. 无处不在的',             'builtin'),
  ('scrutinize',    '/ˈskruːtənaɪz/',   '/ˈskruːtənaɪz/',   'v. 仔细检查；审视',           'builtin'),
  ('alleviate',     '/əˈliːvieɪt/',     '/əˈliːvieɪt/',     'v. 减轻；缓和',               'builtin')
ON CONFLICT (word) DO NOTHING;
