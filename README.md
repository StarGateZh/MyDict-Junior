# MyDict Junior · 1990 初级英语复习导航与微卡片

面向 **1977 年出生、约 1990–1993 年读初中** 一代定制的**零广告英语重温与词典微卡片站**。以当年的「*This is a pen.*」到常用时态语法与例句为主线，配合精简高速的双语词库与 **「旧意 → 新意 + 生活类比」SM-2 记忆微卡片**，专为 **DeployVera 免费容器平台（Railpack · 端口 `3000` · `512 MB RAM`）** 轻量化优化。

> **灾备与迁移**：见 [**RECOVERY.md · 灾备恢复与跨平台迁移手册**](./RECOVERY.md)。

---

## 核心特性

1. **1990 初中英语时光机 · 6 关词/句/语法复习导航（`/api/curriculum`）**
   - **第 1 关**：教室与第一句话（26 字母发音规则、`a/an/the`、`this/that`、`be` 动词）
   - **第 2 关**：问候、代词与单复数（主/宾/物主代词对比、复数变化、`Excuse me / How are you?`）
   - **第 3 关**：每天的习惯（一般现在时、动词三单 `-s/-es`、`do/does`、`in/on/at`）
   - **第 4 关**：此刻与昨天（现在进行时、一般过去时、`was/were` 与高频不规则动词）
   - **第 5 关**：计划、能力与对比（`be going to / will`、`can/may/must`、形容词比较级最高级）
   - **第 6 关**：完成态与「旧词新意」桥接（现在完成时、`there be`、将 `save / window / cloud / branch / address` 等初中词汇连上今日数字生活）
   - 每关内置 **单词美/英/慢速发音 + 语法大白话卡片 + 经典例句跟读 + 随堂 3 选 1 小测 + 一键收进微卡片**。
2. **精简高效双语词库（共 51.1 万条 · 压缩仅 14.4 MB，秒级初始化）**
   - **英语词库（452,722 条，`11.31 MB`）**：《新概念英语句库》（5,488 条优先例句）、《朗道英汉词典》（实用精简 23.4 万条）、《新东方词根词缀》（1.2 万条）、《朗道汉英词典》（20 万条）。
   - **汉语词库（58,997 条，`3.13 MB`）**：《现代汉语词典》。
3. **安全加固、护眼与极简设计**
   - 默认隐藏 `/docs`、`/redoc`、`/openapi.json`；配置完整 HTTP 安全响应头与 `/api/auth` 防爆破限流（每分钟 8 次错密后触发 `429`）；支持 `A / A+ / A++` 三档正文字号与浅/深色切换；配套静态 SVG/ICO/PWA 图标。

---

## 本地运行与测试

```bash
pip install -r requirements.txt
# 1. 如需重新从 .ld2 提取压缩种子：
python scripts/build_seed.py
# 2. 启动（未配置 DATABASE_URL 时自动使用本地 SQLite）：
uvicorn main:app --host 0.0.0.0 --port 3000
```

## 环境变量说明

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `PORT` | `3000` | 服务监听端口（监听 `0.0.0.0`） |
| `DATABASE_URL` | 空（回退本地 SQLite） | 托管 PostgreSQL 连接串 |
| `APP_PASSWORD` | 空（免密） | 建议设置单密码访问锁 |
| `SESSION_SECRET` | 基于 `APP_PASSWORD` 自动派生 | 可选自定义 Cookie HMAC 签名密钥 |
| `ENABLE_OPENAPI_DOCS` | `false` | 设为 `true` 时开放 `/docs` 与 `/openapi.json` |
| `LOCAL_DB_PATH` | `data/mydict_junior_local.db` | 本地 SQLite 路径 |
