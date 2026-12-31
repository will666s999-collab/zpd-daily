# 每日认知拓展专栏（全自动后台更新部署包）

这是一个**零服务器费用、微信内置浏览器免梯子直开、每天定时全自动更新**的个人专栏网页项目。一次性部署完成后，你只需要把生成的唯一网址发给朋友，以后每天早上会自动更新新文章，你和朋友各自划的线与思考笔记都保存在各自手机/电脑本地，互不干扰。

## 目录说明

- `index.html`：纯离线零外链、已做微信防裁切适配的网页阅读器（打开时自动拉取最新 `articles.json`）
- `articles.json`：已内置第 1～8 期文章的数据文件（以后每天自动追加新期数）
- `scripts/generate_daily.py`：零依赖 Python 自动写作脚本（读取往期防重复 + 联网核实权威链接）
- `.github/workflows/daily_zpd.yml`：GitHub Actions 每日定时任务配置

---

## 3 步完成一次性部署（约 5 分钟，免费）

### 第 1 步：获取免费的 Gemini API Key
1. 打开 [Google AI Studio API Key 页面](https://aistudio.google.com/apikey)（用你的 Google 账号登录）。
2. 点击 **Create API key**，复制生成的那串密钥保存好（免费额度每天跑 1 篇文章完全够用）。

### 第 2 步：上传到 GitHub 并开启自动更新
1. 登录 [GitHub](https://github.com/)，点击右上角 **+** → **New repository**，新建一个仓库（例如命名为 `zpd-daily`，Public 或 Private 均可）。
2. 把本压缩包解压后的**全部文件和隐藏文件夹**（注意必须包含 `.github` 文件夹！）上传到该仓库根目录。
3. 进入仓库顶部的 **Settings** → 左侧 **Secrets and variables** → **Actions** → 点击 **New repository secret**：
   - Name 填：`GEMINI_API_KEY`
   - Secret 粘贴第 1 步复制的 API Key → 点击 **Add secret**。
4. 点击仓库顶部的 **Actions** → 左侧点击 **每日自动更新认知拓展专栏** → 点击右侧 **Run workflow** 按钮，即可立即测试跑出下一期文章！

### 第 3 步：用 Cloudflare Pages 生成国内/微信直开的永久网址
1. 登录 [Cloudflare Dashboard](https://dash.cloudflare.com/)（免费注册）。
2. 左侧菜单进入 **Workers & Pages** → **Create** → **Pages** → **Connect to Git**。
3. 选择你刚才建的 `zpd-daily` 仓库，构建命令留空，输出目录留空，直接点 **Save and Deploy**。
4. 约 30 秒后会生成一个永久 `https://你的项目名.pages.dev` 网址（如有自己的域名也可以一键绑定，国内和微信内打开更稳）。

以后每天早上 9 点（东京时间；如需改北京时间 9 点，把 `.github/workflows/daily_zpd.yml` 里的 `'0 0 * * *'` 改成 `'0 1 * * *'` 即可），GitHub 会自动生成新文章并更新 `articles.json`，Cloudflare Pages 会在 15 秒内自动刷新网页——你再也不用每天转发了。
