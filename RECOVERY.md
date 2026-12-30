# MyDict Junior · 灾备恢复与跨平台迁移手册

> **核心原则**：源代码、`app/curriculum.py` 课程导航与仅 `14.4 MB` 的精简双语压缩种子全部保存在 GitHub 公开仓库 **`StarGateZh/MyDict-Junior`**。平台托管数据库内仅个人复习卡片（`micro_cards`）需要定期冷备份；手头留一份 JSON 备份即可在任意主机 **3 分钟内完全复原**。

---

## 一、 卡片日常备份与恢复

```bash
# 从线上站一键导出无损 JSON（含 SM-2 进度）+ Markdown 表格到 backups/
python scripts/backup_cards.py --url https://你的域名 --prefix junior --password "<你的密码>"

# 迁移到新站一键合并恢复：
python scripts/backup_cards.py --restore backups/junior-latest.json --url https://新域名 --mode merge --password "<新密码>"
```

网页端也可直接点右上角 **⚙ → 导出 JSON 备份 / 导入 JSON 恢复**。

---

## 二、 任意平台或本机快速恢复

### 1. 本机 1 分钟应急运行
```bash
git clone https://github.com/StarGateZh/MyDict-Junior.git
cd MyDict-Junior
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 3000
```

### 2. 部署到新 DeployVera / Railway / Render / VPS
- **Railpack / Procfile 平台**：直接关联仓库，配好 `DATABASE_URL`（托管 PostgreSQL）与 `APP_PASSWORD` 即可。
- **任意 Docker 主机**：
```dockerfile
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=3000
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 3000
CMD ["python", "main.py"]
```
- 无外部 PostgreSQL 时可用 Docker 卷挂载持久化本地卡片：`-v junior_data:/app/data -e LOCAL_DB_PATH=/app/data/mydict_junior_local.db`。

### 3. 上线验收清单
1. `GET /api/health` → `"ok": true`, `"enReady": true` (`452,722` 条), `"zhReady": true` (`58,997` 条), `"authRequired": true`
2. `GET /openapi.json` → `HTTP 404`
3. 登录后访问 `GET /api/curriculum` → 返回 6 关课程与小测题
4. `GET /api/en/search?q=pen` → 返回 `新概念英语句库`、`朗道英汉词典` 及 `juniorHint`
