# 拾词听写（SnapDictate）

> 面向日常阅读与备考人群的**多源零摩擦英语听写复测全栈平台**  
> 《前端框架应用开发》项目化考核（2026-2027 学年第一学期）

## 一、项目背景与核心亮点

很多人在看英文书、刷阅读真题或浏览技术文档时，习惯把生词随手记在纸条或手机备忘录里（例如 `ephemeral 瞬息即逝 P42`），却因为整理成本高而从未真正听写复测。**拾词听写**把“随手记 → 校对入库 → 双模式听写 → 红笔纠错 → 遗忘曲线复听”打通成一条零摩擦闭环：

1. **多源零摩擦入词**：支持手机原生后置相机拍照压缩、备忘录杂乱文本清洗（完整保留书本页码与个人语境备注）及手动补充；三来源草稿独立保存，左右目标词单选择器实时联动。
2. **离线词典校验与编辑距离纠偏**：内置 `dict_entries` 词典表（支持通过 `scripts/import_ecdict.py` 一键扩容至上万词），未命中拼写自动标黄并给出 Levenshtein 编辑距离修正建议，支持一键修正或「保留原词」。
3. **双模式听写与红笔逐字母 Diff**：
   - **在线拼写模式**：盲打回车即出红笔逐字母 LCS Diff（区分多拼删除线与漏拼红底），整轮结算单事务写库、自动按掌握度重排下次复听日，并支持「立刻只练错词」。
   - **纸笔定时播报模式**：可配连读遍数（1/2/3 遍）、写字留白倒计时（3/5/8 秒）与附带中文朗读，播完后核对纸面手写勾选错词入库。
4. **隐私隔离与 RBAC 运维治理**：
   - 公共词单广场预览与一键克隆强制剥离作者个人 `user_note` 并重置复习进度；
   - 私有词单、词条、听写明细严格做归属校验（跨用户访问返回 `403`）；
   - 管理员专享 `import_logs` 服务端筛选分页审计表与违规公开词单下架功能。

## 二、技术架构

```text
用户浏览器 (Vue 3 + Vite + Pinia + Vue Router 4 + Axios + ECharts)
       │
       ▼ HTTP / HTTPS (80 / 443)
Nginx 静态托管 & 反向代理 (deploy/nginx.conf)
  ├── /          → Vue 3 SPA (try_files 回退，刷新零 404)
  └── /api/*     → FastAPI 后端容器 (Uvicorn + SQLAlchemy 2.0 + PyJWT)
                      ├── SQLite (本地开发零配置) / PostgreSQL 16 (阿里云 ECS 生产)
                      ├── 滚动日志文件 (backend/logs/app.log) + import_logs 审计表
                      └── 可插拔云端视觉 OCR 代理 (未配 Key 自动降级，不阻塞流程)
```

## 三、演示测试账号

后端首次启动会自动建表并幂等初始化演示数据（词典、示例词单、历史红笔听写记录与导入日志）：

| 角色 | 用户名 | 密码 | 权限与演示数据说明 |
| :--- | :--- | :--- | :--- |
| 普通学生 | `demo_student` | `123456` | 含 2 个个人词单（9 词）、待复听队列、错词榜与历史战报；访问 `/api/admin/*` 返回 `403` |
| 管理员 | `admin` | `admin123` | 除普通听写功能外，额外拥有公共词单下架治理与 `import_logs` 条件分页审计权限 |

## 四、本地开发启动（Windows PowerShell 7+）

需要同时开启**两个终端**（一个运行后端，一个运行前端）：

### 1. 启动后端（FastAPI + SQLite）

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

启动后可访问：
- 后端健康检查：`http://127.0.0.1:8000/api/health`
- Swagger 在线接口文档：`http://127.0.0.1:8000/docs`

### 2. 启动前端（Vue 3 + Vite）

```powershell
cd frontend
pnpm install
pnpm dev
```

访问前端地址：`http://127.0.0.1:5173`（开发期 Vite 自动将 `/api/*` 代理至 `http://127.0.0.1:8000`）。

## 五、阿里云 ECS 生产部署（Docker Compose + PostgreSQL 16 + Nginx）

### 1. 服务器前置准备（Ubuntu / Alibaba Cloud Linux）

1. 在阿里云控制台安全组放行入方向端口：`22`（SSH）、`80`（HTTP）、`443`（HTTPS）。
2. 安装 Docker 与 Docker Compose 插件，拉取代码到 `/opt/snapdictate`。

### 2. 配置生产环境变量

```bash
cd /opt/snapdictate
cp .env.example .env
# 生成 64 位高熵 JWT 密钥并写入 .env
openssl rand -hex 32
nano .env
```

请务必在 `.env` 中修改以下字段（严禁把真实 `.env` 提交到 Git）：
- `POSTGRES_PASSWORD`：替换为强密码
- `JWT_SECRET`：替换为 `openssl rand -hex 32` 输出
- `CORS_ORIGINS`：替换为你的公网访问地址，例如 `https://dictate.yourdomain.com` 或 `http://<ECS公网IP>`
- （可选）`OCR_API_BASE` / `OCR_API_KEY` / `OCR_MODEL`：配置兼容 OpenAI Vision 协议的视觉模型即可开启云端拍照 OCR；留空则自动优雅降级。

### 3. 一键构建并守护启动

```bash
docker compose up -d --build
docker compose ps
curl -s http://127.0.0.1/api/health
```

所有容器均配置了 `restart: unless-stopped` 与健康检查，重启服务器或进程异常退出时会自动拉起。

> **HTTPS 建议**：若已绑定备案域名，可在宿主机安装 Nginx/Caddy 或 Certbot 申请免费 Let's Encrypt 证书，并将 `.env` 中的 `WEB_PORT=8080` 映射到本地回环由宿主机 443 反代转发；使用 HTTPS 可保证手机移动端浏览器稳定调用相机与语音能力。

## 六、运维四件套：日志、定时备份与回滚方案

### 1. 日志查询
- **容器标准输出**：`docker compose logs -f --tail=100 backend`
- **持久化滚动文件日志**：宿主机 `./backend/logs/app.log`（按天自动切分，保留 7 天）
- **业务审计日志**：使用 `admin` 登录后在「复听与学情」底部在线检索 `import_logs`

### 2. 数据库每日自动备份

```bash
chmod +x scripts/backup_db.sh scripts/restore_db.sh
# 手动测试一次备份
./scripts/backup_db.sh
```

写入宿主机 `crontab -e`，每日凌晨 03:00 自动执行 `pg_dump` 压缩备份并保留最近 7 天：

```cron
0 3 * * * cd /opt/snapdictate && ./scripts/backup_db.sh >> ./backups/backup.log 2>&1
```

### 3. 版本发布与异常回滚

1. **发布前打标签**：`git tag v1.0.0 && git push origin v1.0.0`
2. **代码快速回滚**：
   ```bash
   git checkout v1.0.0
   docker compose up -d --build
   ```
3. **数据库快照恢复**：
   ```bash
   ./scripts/restore_db.sh ./backups/snapdictate_YYYYMMDD_HHMMSS.sql.gz
   ```

## 七、离线词典扩容与超星作业洁净打包

- **可选扩容离线词典（ECDICT）**：
  ```powershell
  .\backend\.venv\Scripts\python.exe scripts\import_ecdict.py --csv .\ecdict.csv --tags cet4,cet6,ky,ielts --limit 15000 --dry-run
  ```
- **一键生成超星洁净提交压缩包**（自动剔除 `.env`、`node_modules`、`.venv`、`dist`、`*.db`、`logs` 并做安全审计）：
  ```powershell
  pwsh -NoProfile -File .\scripts\pack_chaoxing.ps1 -Seq 01 -StudentId 2024000001 -Name 你的姓名
  ```

## 八、10 分钟无 PPT 现场答辩演示路线建议

1. **登录与鉴权（1 min）**：直接访问未登录地址展示自动跳 `/login`；用 `demo_student` 登录展示持久化 JWT。
2. **多源速录导入（2.5 min）**：演示备忘录粘贴含页码中文杂乱文本并保留个人备注；切换拍照 tab 演示手写样本识别、3 个标黄词编辑距离一键纠偏、新建词单确认入库，刷新页面验证真落库。
3. **词单管理与公共广场（1.5 min）**：展示搜索筛选、服务端分页、公共广场克隆自动剥离作者备注。
4. **双模式听写考场（2.5 min）**：演示在线拼写故意漏拼 1 字母触发红笔 LCS Diff 战报与「立刻只练错词」；切纸笔模式演示定时播报与核对结算。
5. **复听看板与 RBAC 运维（2.5 min）**：展示 ECharts 14/30 天折线图、错词榜、点开历史明细弹窗回看红笔批改；切换 `admin` 展示 `import_logs` 条件筛选表、公开词单下架以及服务器日志/备份脚本。

## 九、开发里程碑

- [x] **M1**：工程骨架、7 张表建表与种子数据、FastAPI 认证鉴权与结构化日志、Vue 3 + Vite 登录守卫与响应式主壳
- [x] **M2**：速录导入全栈接入（备忘录解析、拍照 OCR 可插拔代理、编辑距离纠偏、事务入库与日志）
- [x] **M3**：词单管理与公共词单广场（CRUD、搜索筛选、后端分页、去备注克隆与 403 越权防护）
- [x] **M4**：双模式听写考场、红笔逐字母 Diff、ECharts 复听看板与管理员审计后台
- [x] **M5**：阿里云 ECS 部署编排（Dockerfile / docker-compose / Nginx）、定时备份回滚脚本、词典扩容与超星洁净打包工具（待推送至个人 ECS 公网实机运行）
