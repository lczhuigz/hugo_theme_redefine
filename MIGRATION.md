# Hexo + Redefine → Hugo + hugo-theme-redefine 完整迁移指南

本指南提供从 **Hexo (`hexo-theme-redefine`)** 无痛迁移到 **Hugo (`hugo-theme-redefine`)** 的完整步骤、配置映射、Shortcode 对照、验证清单与部署方案。

---

## 一、环境准备

### 安装 Hugo Extended（必需）

建议安装 **Hugo Extended v0.128.0+**（本主题在 **v0.173.1 Extended** 上完成验证）：

- **Windows**：
  ```powershell
  winget install --id Hugo.Hugo.Extended --exact --source winget
  ```
- **macOS**：
  ```bash
  brew install hugo
  ```
- **Linux（Debian/Ubuntu）**：
  前往 [Hugo Releases](https://github.com/gohugoio/hugo/releases) 下载 `hugo_extended_*_linux-amd64.deb` 并执行 `sudo dpkg -i`。

验证安装：
```bash
hugo version
# 应看到 +extended 字样
```

> **提示**：普通使用和部署博客**不需要安装 Node.js**。只有需要二次开发主题样式（`styles/`）或脚本（`assets/js/`）时才需要 Node.js + pnpm。

---

## 二、创建新 Hugo 站点并引入主题

推荐将新站点与旧 Hexo 源码并列存放（**保留原 Hexo 目录作为备份**）：

```bash
# 1. 创建新站点目录
mkdir hugo-blog && cd hugo-blog
mkdir -p themes

# 2. 将 hugo-theme-redefine 放入 themes/（本地复制或 git submodule 均可）
cp -r ../hugo-theme-redefine themes/hugo-theme-redefine
# 若后续要以 submodule 引入：
# git submodule add <your-theme-repo-url> themes/hugo-theme-redefine
```

---

## 三、一键自动迁移（推荐）

主题内置了自动化迁移脚本 `scripts/migrate-from-hexo.py`，依赖 `PyYAML`：

```bash
pip install pyyaml

python hugo-theme-redefine/scripts/migrate-from-hexo.py \
  ./blog_source \
  ./hugo-blog \
  --theme hugo-theme-redefine
```

脚本会自动完成以下工作：

1. 将 `_config.yml` 转换为 `hugo.yaml`（保留 `url`、`language`、`timezone`、永久链接格式 `/:year/:month/:day/:contentbasename/`、分页、Atom feed 路径、MathJax 与相关文章配置）。
2. 将 `_config.redefine.yml` 转换为 `config/_default/params.yaml`，自动把 `navbar.links` 和 `home.sidebar.links` 转换为**保持顺序的数组格式**，并自动修正类似 `ture` → `true` 的布尔拼写笔误。
3. 将 `source/_posts/**/*.md` 迁移到 `content/posts/`：
   - 规范化 Front Matter（`updated` → `lastmod`、`thumbnail` 自动补全前导 `/`、补齐 `draft: false`）。
   - 自动转换 `{% callout ... %}...{% endcallout %}`（含**嵌套 callout**）、`{% folding %}`、`{% note %}` 为 Hugo Shortcode，同时跳过 fenced code block 防止误伤示例代码。
4. 迁移自定义页面（`bookmarks`、`essays`、`friends`、`masonry`、`categories`、`tags`）并补齐 `content/archives/index.md`。
5. 将 `source/_data/*.yml` 复制到 `data/`。
6. 将 `source/images/` 与 `source/audio/` 复制到 `static/`（可加 `--skip-audio` 跳过大音频文件）。

> 如果迁移后的 `themes/hugo-theme-redefine` 还没拷贝到新站点，可手动拷贝，或在 `hugo.yaml` 中指定 `themesDir: ..`（适合本地开发测试）。

---

## 四、手动迁移对照表（核对/定制用）

### 1. 主配置对照（`_config.yml` → `hugo.yaml`）

| Hexo `_config.yml` | Hugo `hugo.yaml` | 说明 |
| --- | --- | --- |
| `url` | `baseURL` | 末尾必须保留 `/` |
| `language: zh-CN` | `locale: zh-CN` + `defaultContentLanguage: zh-cn` | Hugo v0.158+ 已用 `locale` 替代 `languageCode`；建议同时开启 `hasCJKLanguage: true` |
| `title` | `title` | 站点标题 |
| `timezone: 'Asia/Shanghai'` | `timeZone: Asia/Shanghai` | 时区 |
| `permalink: :year/:month/:day/:title/` | `permalinks.posts: /:year/:month/:day/:contentbasename/` | 保持与原 Hexo URL 一致 |
| `index_generator.per_page: 10` | `pagination.pagerSize: 10` | 首页分页数量 |
| `pagination_dir: page` | `pagination.path: page` | 分页路径 |
| `feed.path: atom.xml` | 需在站点 `hugo.yaml` 中声明 `mediaTypes` / `outputFormats` / `outputs`（脚本已自动生成） | 产物为 `public/atom.xml`、`public/search.json`、`public/masonry/data.json` |
| `mathjax` | `params.plugins.mathjax` | 见下表 |

> **重要（Hugo v0.158+ 必加配置）**：若手动迁移而非使用脚本，请务必在站点 `hugo.yaml` 中包含 `markup.goldmark.renderer.unsafe: true`、`mediaTypes`（`application/atom+xml`）、`outputFormats`（`SearchJSON` / `Atom` / `MasonryJSON`）以及 `outputs.home`（见 `scripts/migrate-from-hexo.py`）。

### 2. 主题配置对照（`_config.redefine.yml` → `config/_default/params.yaml`）

绝大多数区块与 `_config.redefine.yml` **1:1 同名对应**（`info`、`defaults`、`colors`、`global`、`fontawesome`、`home_banner`、`navbar`、`home`、`articles`、`comment`、`footer`、`inject`、`plugins`、`page_templates`），**唯一需要调整结构的地方**是导航栏和侧边栏链接（因为 Hugo 的 map 不保证顺序）：

```yaml
# Hexo 原写法（map）
navbar:
  links:
    Home:
      path: /
      icon: fa-regular fa-house
    Links:
      icon: fa-regular fa-link
      submenus:
        教育网联合镜像站: https://mirrors.cernet.edu.cn/

# Hugo 推荐写法（有序数组）
navbar:
  links:
    - name: Home
      path: /
      icon: fa-regular fa-house
    - name: Links
      icon: fa-regular fa-link
      submenus:
        - name: 教育网联合镜像站
          url: https://mirrors.cernet.edu.cn/
```

`home.sidebar.links` 同理使用 `- name: / path: / icon:` 数组格式。

### 3. 文章 Front Matter 对照

| Hexo | Hugo | 说明 |
| --- | --- | --- |
| `title` | `title` | 文章标题 |
| `date: 2025-08-24 20:12:50` | `date: 2025-08-24T20:12:50+08:00` | 建议携带时区偏移 |
| `updated` | `lastmod` | 最后更新时间 |
| `tags` / `categories` | `tags` / `categories` | 统一为 YAML 数组 |
| `thumbnail` / `cover` / `banner` | `thumbnail` / `cover` / `banner` | 建议以 `/` 开头 |
| `excerpt` | `excerpt` | 摘要，支持 Markdown；设为 `"false"` 可隐藏摘要 |
| `sticky: true` | `sticky: true` | 首页置顶 |
| `expires: 2026-12-31` | `expires: 2026-12-31` | 过期提醒 |
| `license: cc_by_nc_sa` | `license: cc_by_nc_sa` | 单篇覆盖默认版权协议 |
| `mathjax: true` | `mathjax: true` 或 `math: true` | 单篇按需开启 MathJax |
| `comment: false` | `comment: false` | 单篇关闭评论 |

### 4. Hexo Tag Plugin → Hugo Shortcode 对照

| 功能 | Hexo 原语法 | Hugo Shortcode |
| --- | --- | --- |
| 简单提示框 | `{% callout info %}内容{% endcallout %}` | `{{< callout info >}}内容{{< /callout >}}` |
| 带图标与标题 | `{% callout default fa-info 标题 %}内容{% endcallout %}` | `{{< callout type="default" icon="fa-info" title="标题" >}}内容{{< /callout >}}` |
| 嵌套提示框 | `{% callout orange %}...{% callout info %}...{% endcallout %}{% endcallout %}` | `{{< callout orange >}}...{{< callout info >}}...{{< /callout >}}{{< /callout >}}` |
| 旧 note 标签 | `{% note info %}内容{% endnote %}` | `{{< note info >}}内容{{< /note >}}` |
| 折叠面板 | `{% folding yellow::点击展开 %}内容{% endfolding %}` | `{{< folding style="yellow" title="点击展开" >}}内容{{< /folding >}}` |
| 网格布局 | `{% grid cols=2 gap=16 %}...{% endgrid %}` | `{{< grid cols=2 gap=16 >}}...{{< /grid >}}` |
| 按钮 | `{% button text="GitHub" url="..." icon="fa-brands fa-github" %}` | `{{< button text="GitHub" url="..." icon="fa-brands fa-github" >}}` |
| 标签页 | `{% tabs %}<!-- tab 标题 -->内容<!-- endtab %}{% endtabs %}` | `{{< tabs >}}{{< tab title="标题" >}}内容{{< /tab >}}{{< /tabs >}}` |

### 5. 特殊页面与数据文件迁移

| 页面 | 数据文件（原 `source/_data/` → 新 `data/`） | Hugo 页面文件 |
| --- | --- | --- |
| 归档 | 无 | `content/archives/index.md` (`template: archives`, `layout: archives`) |
| 分类 | 无 | `content/categories/_index.md` (`template: categories`) |
| 标签 | 无 | `content/tags/_index.md` (`template: tags`) |
| 书签 | `data/bookmarks.yml` | `content/bookmarks/index.md` (`template: bookmarks`) |
| 说说/随笔 | `data/essays.yml` | `content/essays/index.md` (`template: essays`) |
| 友链 | `data/links.yml` | `content/friends/index.md` (`template: friends`) |
| 照片墙 | `data/masonry.yml` | `content/masonry/index.md` (`template: masonry`) |

---

## 五、本地预览与构建验证

```bash
cd hugo-blog

# 本地开发预览（热更新）
hugo server -D

# 生产构建（输出到 public/）
hugo --gc --minify
```

### 功能验收清单

- [ ] 首页全屏 Banner（明/暗模式壁纸自动切换、打字机字幕、社交图标、抖音二维码弹窗）
- [ ] 导航栏自动隐藏、渐变毛玻璃、下拉菜单、移动端抽屉菜单
- [ ] 首页右侧/左侧边栏（头像、作者等级徽章、标签/分类/文章统计、公告、快捷链接）
- [ ] 文章卡片（封面图缩放、摘要、发布日期、分类/标签徽章、阅读全文）
- [ ] 文章详情页：
  - [ ] macOS 风格代码块、行号、语法高亮随明暗模式切换、复制与折叠按钮
  - [ ] Callout 提示框（含嵌套与带标题）
  - [ ] Mermaid 流程图渲染与明暗模式联动
  - [ ] MathJax 行内/块级公式渲染
  - [ ] 右侧浮动 TOC 目录与高亮跟随、折叠切换
  - [ ] 字数与阅读时长估算（hover 切换）
  - [ ] 版权声明卡片与推荐阅读卡片
  - [ ] Waline（或其他）评论系统加载及暗黑模式适配
- [ ] 本地站内搜索（点击放大镜弹出搜索框，读取 `/search.json`）
- [ ] 全局 APlayer 音乐播放器与 `.lrc` 歌词加载
- [ ] 书签页（左侧吸顶分类导航、Emoji 与远程图片兼容）
- [ ] 说说页（时间线气泡卡片与相对时间格式化）
- [ ] 标签页（blur / cloud 两种样式）与分类页
- [ ] 页脚运行时间计时器（number-flow 翻页动画）、全站字数统计、Vercount 访问量、ICP 备案
- [ ] 滚动进度条、右下角齿轮工具菜单与百分比回顶按钮
- [ ] `/atom.xml`、`/search.json`、`/masonry/data.json`、`/404.html` 正常生成

---

## 六、部署方案（以 GitHub Pages 为例）

在博客仓库创建 `.github/workflows/deploy.yml`：

```yaml
name: Deploy Hugo site to GitHub Pages

on:
  push:
    branches: ["main"]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: "pages"
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          submodules: recursive
          fetch-depth: 0

      - name: Setup Hugo Extended
        uses: peaceiris/actions-hugo@v3
        with:
          hugo-version: "0.173.1"
          extended: true

      - name: Setup Pages
        id: pages
        uses: actions/configure-pages@v5

      - name: Build with Hugo
        run: hugo --gc --minify --baseURL "${{ steps.pages.outputs.base_url }}/"

      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3
        with:
          path: ./public

  deploy:
    environment:
      name: github-pages
      url: ${{ steps.pages.outputs.page_url }}
    runs-on: ubuntu-latest
    needs: build
    steps:
      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4
```

若使用 **Cloudflare Pages** / **Vercel** / **Netlify**：
- 构建命令：`hugo --gc --minify`
- 输出目录：`public`
- 环境变量：`HUGO_VERSION=0.173.1`

> 若绑定了自定义域名（如 `https://blog.lczhuigz.cn/`），请在 `static/CNAME` 写入 `blog.lczhuigz.cn`（GitHub Pages 部署时保留）。

---

## 七、针对当前博客 (`lczhuigz's Blog`) 的迁移注意点

1. **`_config.redefine.yml` 拼写修正**：原配置中 `plugins.feed.enable: ture` 拼写有误，迁移脚本已自动修正为 `true`。
2. **相对路径 `thumbnail`**：`xiaomi-keep-sports-page.md` 中的 `thumbnail: images/pic/sport-page/sport-page.png` 缺少前导 `/`，脚本已自动补齐，主题模板本身也做了兼容。
3. **Callout 语法**：`essay.md`、`hello-world.md`、`青云志.md` 中的 `{% callout ... %}`（含嵌套和带标题格式）均已自动转换为 Hugo Shortcode。
4. **Bookmarks Emoji 图标**：`bookmarks.yml` 中贪吃蛇/推箱子的 `image: 🐍` 在主题模板中已专门支持 Emoji 居中渲染，不再错误触发图片加载失败。
5. **APlayer 音频路径**：原路径 `/audio/muisc/...`（保留原始拼写以兼容现有资源），迁移时完整复制 `source/audio/` 即可正常播放并显示歌词。
6. **关于 `about` / `gallery` 外链**：原配置指向独立站点 `https://me.lczhuigz.cn/about` 与 `https://gallery.lczhuigz.cn/`，迁移后原样保留。
7. **Node.js 依赖彻底归零**：不再需要 `nodejieba`、`hexo-wordcount`、`hexo-generator-searchdb`、`hexo-filter-mermaid-diagrams` 等易出编译问题的原生包，相关阅读时间、CJK 字数统计、相关文章推荐、搜索索引、Atom Feed、Mermaid 渲染均已由 Hugo + 主题原生实现。

---

## 八、常见问题（FAQ）

1. **Q：为什么 `hugo server` 看不到样式变化？**
   - 修改 `styles/` 或 `assets/js/` 后需要在主题目录运行 `pnpm build` 重新生成 `static/css/build/` 与 `static/js/build/`。
2. **Q：修改 `params.yaml` 中的键名没有生效？**
   - 检查是否遵循了 `navbar.links` / `home.sidebar.links` 的数组格式，以及模板中 Hugo 将 map key 转为小写的特性。
3. **Q：文章在首页不显示？**
   - 检查文章是否放在 `content/posts/`，以及 Front Matter 中 `draft` 是否为 `false`。
4. **Q：评论区不显示或路径串了？**
   - 检查 `params.yaml` 中 `comment.enable: true`、`comment.system: waline`、`comment.config.waline.serverUrl` 是否正确；Waline 基于 `location.pathname` 匹配，确保 `permalinks.posts` 与原 Hexo 一致即可**无缝保留全部历史评论**。
5. **Q：切换页面后 Mermaid / 数学公式没有渲染？**
   - 检查是否保留了 `data-swup-reload-script` 属性，或在配置中临时关闭 `global.single_page: false` 测试对比。
