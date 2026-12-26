# hugo-theme-redefine

[Hexo Theme Redefine](https://github.com/EvanNotFound/hexo-theme-redefine) 的 **Hugo 移植版**，完整保留原主题的视觉设计、交互体验与功能模块，并彻底摆脱 Hexo 与 Node.js 构建依赖。

## 主要特性

- **视觉与交互 1:1 复刻**：复用上游 Tailwind CSS v4 样式系统、Chillax / Geist / Geist Mono 字体、FontAwesome 图标库与动效。
- **Swup 单页无刷新切换** + 无闪烁明暗主题切换（`REDEFINE-THEME-STATUS`）。
- **全功能支持**：
  - 全屏首页 Banner（固定/静态模式、明暗双壁纸、Typed.js 打字机字幕、一言 Hitokoto、社交链接与二维码弹窗）
  - 侧边栏（作者卡片、等级徽章、统计、公告、快捷链接）
  - macOS 风格代码块（Hugo Chroma 高亮 + Light/Dark 双主题变量映射 + 复制 + 折叠）
  - Mermaid 图表（明暗模式自动重绘）
  - MathJax 数学公式（按需或全局启用）
  - 右侧吸顶 TOC 目录（滚动高亮跟随 + 滑动指示器 + 折叠开关）
  - 本地站内搜索（`/search.json`）
  - 评论系统（Waline、Gitalk、Twikoo、Giscus、Artalk、Utterances）
  - APlayer 音乐播放器（fixed / mini 模式 + `.lrc` 歌词）
  - 图片灯箱查看器（含 EXIF 信息）
  - 专属页面模板：归档、分类、标签（blur / cloud）、书签（含 Emoji 支持）、说说/随笔、友情链接、照片墙（Masonry）
  - Atom 订阅源（`/atom.xml`）、CJK 感知字数统计与阅读时长、版权声明卡片、过期提醒、相关文章推荐
  - 页脚运行时间翻页动画（number-flow）、Vercount 访问量统计、ICP 备案
- **Writing Shortcodes**：`callout`（支持嵌套与带标题）、`note`、`folding`、`grid`、`button`、`tabs` / `tab`。
- **零 Node.js 运行时**：预编译 CSS/JS 随主题提供，只需安装 **Hugo Extended** 即可直接使用。

## 快速开始

详见完整迁移文档：[MIGRATION.md](./MIGRATION.md)

AI 协作约束规范见：[agent.md](./agent.md)

## 开发主题

```bash
pnpm install
pnpm build       # 构建 Tailwind CSS v4 与 esbuild JS
pnpm build:css   # 仅构建 CSS
pnpm build:js    # 仅构建 JS
```

## 许可证

与上游 `hexo-theme-redefine` 保持一致，采用 [GPL-3.0](./LICENSE) 许可证。致谢原作者 [EvanNotFound](https://github.com/EvanNotFound)。
