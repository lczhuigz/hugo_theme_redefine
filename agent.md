# agent.md — hugo-theme-redefine AI 协作约束规范

> 本文件用于约束所有 AI 编程助手（Antigravity / Claude Code / Codex / Cursor 等）在维护 `hugo-theme-redefine` 主题或基于本主题的 Hugo 博客时的行为边界、架构约定与验证标准。

## 1. 项目定位与核心原则

- 本项目是 [Hexo Theme Redefine](https://github.com/EvanNotFound/hexo-theme-redefine) 的 **Hugo 移植版**（许可证：GPL-3.0）。
- **核心目标**：视觉效果、交互体验、暗黑模式、响应式布局、功能特性与 `hexo-theme-redefine` 保持高度一致，同时享受 Hugo 毫秒级构建速度与零 Node.js 运行时依赖。
- **终端用户零 Node.js 原则**：`static/css/build/` 与 `static/js/build/` 为预编译产物并随仓库提交。普通博客用户只需安装 **Hugo Extended** 即可直接构建或预览；仅当修改 `styles/` 或 `assets/js/` 时才需要执行 `pnpm build`。
- **严禁破坏性操作**：
  - 未经用户明确许可，**不得**执行 `git push`、`git reset --hard`、强制覆盖远程分支或删除用户原始文章/媒体文件。
  - 涉及 Hexo 迁移时，**不得**直接修改用户的原始 Hexo 仓库（如 `blog_source/`），应在目标目录生成或修改。

## 2. 目录结构与所有权边界

| 目录 / 文件 | 职责说明 | 修改规则 |
| --- | --- | --- |
| `hugo.toml` | 主题默认配置（outputFormats、markup、params 默认值） | 新增配置项时同步更新默认值与文档 |
| `theme.toml` | Hugo 主题元数据与 `min_version` | 仅在版本或元数据变更时修改 |
| `layouts/` | Go 模板、组件 partials、render hooks、shortcodes | 核心 HTML 模板目录 |
| `layouts/_default/_markup/` | Markdown 渲染钩子（代码块、Mermaid、图片懒加载、外链图标） | 保持与 Redefine CSS/JS 选择器一致 |
| `layouts/shortcodes/` | `callout` / `note` / `folding` / `grid` / `button` / `tabs` / `tab` | 保持参数兼容与嵌套能力 |
| `styles/` | Tailwind CSS v4 输入与各组件/插件样式源码 | 样式改动必须改这里并运行 `pnpm build:css` |
| `assets/js/` | 浏览器端 ES Module 源码与第三方 libs | JS 改动必须改这里并运行 `pnpm build:js` |
| `static/css/build/` | Tailwind 构建产物及插件 CSS | **禁止手动编辑**，由 `scripts/build.mjs` 生成 |
| `static/js/build/` | esbuild 构建产物及 `libs/`、`plugins/aplayer.js` | **禁止手动编辑**，由 `scripts/build.mjs` 生成 |
| `static/fonts/`, `fontawesome/`, `webfonts/`, `images/` | 内置字体、图标与默认图片资源 | 不随意删除或替换版权文件 |
| `i18n/` | Hugo 扁平化多语言翻译（`en`, `zh-cn`, `zh-tw`, `es`, `fr`, `ja`） | 用户可见文案必须走 `i18n` |
| `data/redefine_lang/` | 嵌套语言 YAML，供 `export-config.html` 注入 `window.i18n` 与 `window.lang_ago` | 新增语言键时需与 `i18n/` 同步 |
| `scripts/build.mjs` | 统一构建 CSS（Tailwind v4）与 JS（esbuild） | 修改构建管线时更新本文件 |
| `scripts/migrate-from-hexo.py` | Hexo → Hugo 自动化迁移脚本 | 保持幂等、支持嵌套 callout 与代码块保护 |
| `MIGRATION.md` | 完整迁移步骤与对照文档 | 配置/Shortcode 变更时同步更新 |

## 3. 模板与配置硬约束（Hugo 特有陷阱）

1. **`.Site.Params` 大小写规则**：
   - Hugo 会自动将 `params` 下的所有 map key 转为**小写**。
   - `hugo.Data` 替代已移除的 `site.Data`（Hugo v0.156+ 移除）。
   - `locale` 替代已移除的 `languageCode`（Hugo v0.158+ 移除）。
   - `.Description` 替代已废弃的 `.Params.description`（Hugo v0.169+ 废弃）。
   - 模板中读取嵌套参数时必须使用小写，例如：
     - `site.Params.comment.config.waline.serverurl`（而非 `serverUrl`）
     - `site.Params.comment.config.gitalk.clientid`（而非 `clientID`）
     - `site.Params.mainsections`（而非 `mainSections`）
   - 向前端 JS 注入 `window.theme` / `window.config` 时，统一在 `layouts/partials/components/export-config.html` 中显式映射回原大小写键名。

2. **有序菜单规则**：
   - YAML map 在 Hugo 中不保证顺序且会小写 key，因此 `navbar.links`、`home.sidebar.links` 推荐且默认使用**数组结构**（`- name: ... / path: ... / icon: ... / submenus: [...]`）。

3. **代码块与高亮契约**：
   - `assets/js/tools/codeBlock.js` 依赖 `.code-container[data-rel]`、`figure.iseeu.highlight` 以及 `.code .line`。
   - `styles/components/code.css` 已将 Hugo Chroma token 类名（`.k`, `.s`, `.c1`, `.nf`, `.nb` 等）映射到 Redefine 的 `--highlight-*` 变量。
   - 修改 `render-codeblock.html` 时**不得**破坏以上 DOM 结构，否则 macOS 圆点、语言标签、复制按钮、折叠按钮和明暗代码主题切换会失效。

4. **Mermaid 与 Swup 契约**：
   - Mermaid 代码块必须通过 `render-codeblock-mermaid.html` 输出 `<div class="mermaid">...</div>`，确保明暗主题切换和 Swup 页面切换时能重新渲染。
   - 开启 `global.single_page: true`（Swup）时，需要随页面重载的内联/外部脚本必须添加 `data-swup-reload-script` 属性。

5. **TOC 目录契约**：
   - `assets/js/layouts/toc.js` 强依赖 `<ol class="nav"><li class="nav-item"><a class="nav-link" href="#id">...</a><ol class="nav-child">...</ol></li></ol>`。
   - 禁止直接替换成 Hugo 默认的 `{{ .TableOfContents }}`，除非同步改造 `toc.js`。

6. **文章写作与路径规范**：
   - 本地资源（图片、音频、歌词）统一放在站点的 `static/` 下，路径以 `/` 开头（如 `/images/...`、`/audio/...`）。
   - `resolve-url.html` 会自动兼容缺少前导 `/` 的相对路径，但新文章仍建议写规范的 `/images/...`。
   - 文章放在 `content/posts/`，Front Matter 使用 `date`、`lastmod`、`tags`、`categories`、`thumbnail`、`excerpt`、`sticky`、`expires`、`license`、`mathjax`、`comment`、`draft`。
   - 禁止在 Markdown 中写 Hexo Swig 标签（`{% callout %}`），统一使用 Hugo Shortcode（`{{< callout ... >}}`）。

7. **无闪烁暗黑模式**：
   - `head.html` 中的 `REDEFINE-THEME-STATUS` 初始化脚本必须在所有 CSS 加载前内联执行，不得改为 `defer` 或 `async`。

## 4. 样式与前端开发约束

- 使用 **Tailwind CSS v4**（`@import 'tailwindcss';`），严禁引入 Stylus 或 PostCSS 旧插件。
- `styles/theme.css` 中的 `@source` 必须覆盖 `../layouts/**/*.html` 和 `../assets/js/**/*.js`。
- 颜色优先使用 Redefine 设计令牌（`bg-rd-background-100`、`text-rd-gray-1000`、`border-rd-gray-alpha-400`、`text-primary` 等），禁止硬编码破坏暗黑模式的纯黑/纯白背景。
- 不修改 `static/js/build/libs/` 内的第三方压缩库；如必须兼容补丁（如 `aplayer.js` 的可选链），应在 `scripts/build.mjs` 或 `assets/js/` 源码中维护。

## 5. 开发与验证命令

```powershell
# 1. 重建主题静态资源（仅修改 styles/ 或 assets/js/ 时需要）
pnpm install
pnpm build          # 同时构建 CSS 与 JS
pnpm build:css      # 仅构建 Tailwind CSS 与插件样式
pnpm build:js       # 仅构建 esbuild JS 与复制 libs

# 2. 在博客站点目录下验证 Hugo 构建
hugo --gc --minify

# 3. 本地实时预览（在博客站点目录下）
hugo server -D
```

### 提交前检查清单

- [ ] 如果修改了 `styles/` 或 `assets/js/`，已运行 `pnpm build` 且无报错。
- [ ] `hugo --gc --minify` 构建通过，无 template error、无未定义变量报错。
- [ ] 检查生成产物中以下关键文件存在：
  - `public/index.html`
  - `public/search.json`（本地搜索索引）
  - `public/atom.xml`（Atom 订阅源）
  - `public/masonry/data.json`（照片墙数据）
  - `public/404.html`
- [ ] 关键功能回归（首页 Banner + 打字机字幕、明暗主题切换、Swup 无刷新跳转、代码块复制与折叠、Mermaid、TOC 跟随高亮、评论区加载、APlayer、本地搜索弹窗）。
- [ ] 确认未在未经允许的情况下向远程仓库执行 `git push`。

## 6. Git 约定

- 使用 Conventional Commits（`feat:`, `fix:`, `docs:`, `style:`, `refactor:`, `chore:`）。
- 仅在用户明确允许后执行 `git push`。
- 保留 `LICENSE`（GPL-3.0）及原作者 EvanNotFound 署名信息。
