#!/usr/bin/env python3
"""Migrate a Hexo + hexo-theme-redefine blog into a Hugo + hugo-theme-redefine site."""

import argparse
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("Error: PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


CALLOUT_OPEN_RE = re.compile(r"\{%\s*callout\s+([^%]+?)\s*%\}")
CALLOUT_CLOSE_RE = re.compile(r"\{%\s*endcallout\s*%\}")
FOLDING_OPEN_RE = re.compile(r"\{%\s*folding\s+([^%]+?)\s*%\}")
FOLDING_CLOSE_RE = re.compile(r"\{%\s*endfolding\s*%\}")
NOTE_OPEN_RE = re.compile(r"\{%\s*(?:note|notes|subnote)\s+([^%]+?)\s*%\}")
NOTE_CLOSE_RE = re.compile(r"\{%\s*end(?:note|notes|subnote)\s*%\}")


def convert_callout_args(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return "default"
    if "::" in raw:
        left, title = raw.split("::", 1)
        tokens = left.strip().split()
        variant = tokens[0] if tokens else "default"
        icon = next((t for t in tokens[1:] if t.startswith("fa-")), "")
        parts = [f'type="{variant}"']
        if icon:
            parts.append(f'icon="{icon}"')
        if title.strip():
            parts.append(f'title="{title.strip().replace(chr(34), chr(39))}"')
        return " ".join(parts)
    if "=" in raw:
        return raw
    tokens = raw.split()
    variant = tokens[0]
    rest = tokens[1:]
    if not rest:
        return variant
    icon = ""
    title_tokens = []
    for t in rest:
        if t.startswith("fa-") and not icon:
            icon = t
        else:
            title_tokens.append(t)
    title = " ".join(title_tokens).strip()
    if icon and title:
        return f'type="{variant}" icon="{icon}" title="{title.replace(chr(34), chr(39))}"'
    if icon:
        return f'type="{variant}" icon="{icon}"'
    return f'type="{variant}" title="{title.replace(chr(34), chr(39))}"'


def convert_hexo_tags(content: str) -> str:
    """Convert Hexo Swig tag plugins ({% callout ... %}) to Hugo shortcodes.
    Handles nested callouts and leaves fenced code blocks untouched.
    """
    parts = re.split(r"(```[\s\S]*?```)", content)
    for i in range(0, len(parts), 2):
        text = parts[i]
        text = CALLOUT_OPEN_RE.sub(
            lambda m: "{{< callout " + convert_callout_args(m.group(1)) + " >}}",
            text,
        )
        text = CALLOUT_CLOSE_RE.sub("{{< /callout >}}", text)
        text = FOLDING_OPEN_RE.sub(
            lambda m: _convert_folding(m.group(1)),
            text,
        )
        text = FOLDING_CLOSE_RE.sub("{{< /folding >}}", text)
        text = NOTE_OPEN_RE.sub(
            lambda m: "{{< note " + m.group(1).strip() + " >}}",
            text,
        )
        text = NOTE_CLOSE_RE.sub("{{< /note >}}", text)
        parts[i] = text
    return "".join(parts)


def _convert_folding(raw: str) -> str:
    raw = raw.strip()
    if "::" in raw:
        style, title = [x.strip() for x in raw.split("::", 1)]
        return f'{{{{< folding style="{style}" title="{title}" >}}}}'
    if "," in raw:
        style, title = [x.strip() for x in raw.split(",", 1)]
        return f'{{{{< folding style="{style}" title="{title}" >}}}}'
    return f'{{{{< folding {raw} >}}}}'


def normalize_frontmatter(text: str) -> str:
    match = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$", text)
    if not match:
        return text
    fm_raw, body = match.group(1), match.group(2)
    try:
        fm = yaml.safe_load(fm_raw) or {}
    except yaml.YAMLError:
        return text

    # Normalize thumbnail without leading slash
    if isinstance(fm.get("thumbnail"), str):
        thumb = fm["thumbnail"].strip()
        if thumb and not thumb.startswith(("http://", "https://", "//", "/")):
            fm["thumbnail"] = "/" + thumb

    # Normalize date to ISO-like string if datetime
    if "date" in fm and hasattr(fm["date"], "strftime"):
        fm["date"] = fm["date"].strftime("%Y-%m-%dT%H:%M:%S+08:00")
    if "updated" in fm and hasattr(fm["updated"], "strftime"):
        fm["lastmod"] = fm.pop("updated").strftime("%Y-%m-%dT%H:%M:%S+08:00")
    elif "updated" in fm:
        fm["lastmod"] = fm.pop("updated")

    # Convert tags/categories single string to list
    for field in ("tags", "categories"):
        if field in fm and isinstance(fm[field], str):
            fm[field] = [fm[field]]

    if "draft" not in fm:
        fm["draft"] = False

    body = convert_hexo_tags(body)
    dumped = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False).strip()
    return f"---\n{dumped}\n---\n\n{body.lstrip()}"


def convert_nav_links(links: Any) -> list[dict[str, Any]]:
    if isinstance(links, list):
        return links
    if not isinstance(links, dict):
        return []
    out: list[dict[str, Any]] = []
    for name, val in links.items():
        if not isinstance(val, dict):
            out.append({"name": str(name), "path": str(val)})
            continue
        item: dict[str, Any] = {"name": str(name)}
        if "path" in val and val["path"] != "none":
            item["path"] = val["path"]
        if "icon" in val and val["icon"]:
            item["icon"] = val["icon"]
        if "submenus" in val and isinstance(val["submenus"], dict):
            item["submenus"] = [
                {"name": str(sn), "url": str(su)}
                for sn, su in val["submenus"].items()
            ]
        out.append(item)
    return out


def fix_bool_typos(obj: Any) -> Any:
    """Fix common YAML typos like `ture` -> True."""
    if isinstance(obj, dict):
        return {k: fix_bool_typos(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [fix_bool_typos(v) for v in obj]
    if isinstance(obj, str) and obj.strip().lower() == "ture":
        return True
    return obj


def migrate(hexo_dir: Path, hugo_dir: Path, theme_name: str = "hugo-theme-redefine", copy_audio: bool = True) -> None:
    hexo_cfg_path = hexo_dir / "_config.yml"
    redefine_cfg_path = hexo_dir / "_config.redefine.yml"

    if not hexo_cfg_path.exists():
        raise FileNotFoundError(f"Missing {hexo_cfg_path}")

    hexo_cfg = fix_bool_typos(yaml.safe_load(hexo_cfg_path.read_text(encoding="utf-8")) or {})
    redefine_cfg = {}
    if redefine_cfg_path.exists():
        redefine_cfg = fix_bool_typos(yaml.safe_load(redefine_cfg_path.read_text(encoding="utf-8")) or {})

    # Create target directories
    for sub in ("config/_default", "content/posts", "data", "static"):
        (hugo_dir / sub).mkdir(parents=True, exist_ok=True)

    # 1. Build hugo.yaml
    site_url = hexo_cfg.get("url", "https://example.com/")
    if not str(site_url).endswith("/"):
        site_url = str(site_url) + "/"
    lang = str(hexo_cfg.get("language", "zh-CN"))
    hugo_cfg = {
        "baseURL": site_url,
        "locale": lang,
        "defaultContentLanguage": lang.lower(),
        "title": hexo_cfg.get("title", "My Blog"),
        "theme": theme_name,
        "timeZone": hexo_cfg.get("timezone", "Asia/Shanghai"),
        "hasCJKLanguage": lang.lower().startswith(("zh", "ja", "ko")),
        "permalinks": {
            "posts": "/:year/:month/:day/:contentbasename/",
        },
        "taxonomies": {
            "category": "categories",
            "tag": "tags",
        },
        "pagination": {
            "pagerSize": (hexo_cfg.get("index_generator") or {}).get("per_page", 10),
            "path": hexo_cfg.get("pagination_dir", "page"),
        },
        "related": {
            "includeNewer": True,
            "threshold": 50,
            "toLower": True,
            "indices": [
                {"name": "keywords", "weight": 100},
                {"name": "tags", "weight": 80},
                {"name": "categories", "weight": 60},
                {"name": "date", "weight": 10},
            ],
        },
        "markup": {
            "goldmark": {
                "renderer": {
                    "unsafe": True,
                }
            }
        },
        "mediaTypes": {
            "application/atom+xml": {"suffixes": ["xml"]},
        },
        "outputFormats": {
            "SearchJSON": {
                "mediaType": "application/json",
                "baseName": "search",
                "isPlainText": True,
                "notAlternative": True,
            },
            "Atom": {
                "mediaType": "application/atom+xml",
                "baseName": "atom",
                "isPlainText": False,
            },
            "MasonryJSON": {
                "mediaType": "application/json",
                "baseName": "data",
                "path": "masonry",
                "isPlainText": True,
                "notAlternative": True,
            },
        },
        "outputs": {
            "home": ["HTML", "SearchJSON", "Atom", "MasonryJSON"],
        },
    }
    (hugo_dir / "hugo.yaml").write_text(
        yaml.safe_dump(hugo_cfg, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    # 2. Build config/_default/params.yaml from _config.redefine.yml
    params = dict(redefine_cfg)
    params.pop("developer", None)
    params.pop("cdn", None)
    params["description"] = hexo_cfg.get("description", "")
    params["keywords"] = hexo_cfg.get("keywords", "")
    params["author"] = hexo_cfg.get("author", "")
    params["mainSections"] = ["posts"]

    # Convert ordered nav & sidebar links
    if "navbar" in params and isinstance(params["navbar"], dict) and "links" in params["navbar"]:
        params["navbar"]["links"] = convert_nav_links(params["navbar"]["links"])
    if (
        "home" in params
        and isinstance(params["home"], dict)
        and isinstance(params["home"].get("sidebar"), dict)
        and "links" in params["home"]["sidebar"]
    ):
        params["home"]["sidebar"]["links"] = convert_nav_links(params["home"]["sidebar"]["links"])

    # Convert Hexo mathjax config into params.plugins.mathjax
    if "mathjax" in hexo_cfg and isinstance(hexo_cfg["mathjax"], dict):
        plugins = params.setdefault("plugins", {})
        plugins["mathjax"] = {
            "enable": bool(hexo_cfg["mathjax"].get("every_page", False)),
            "every_page": bool(hexo_cfg["mathjax"].get("every_page", False)),
            "single_dollars": bool(hexo_cfg["mathjax"].get("single_dollars", True)),
            "cdn": "https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js",
        }

    # Ensure feed path from Hexo config
    if "feed" in hexo_cfg and isinstance(hexo_cfg["feed"], dict):
        plugins = params.setdefault("plugins", {})
        feed_cfg = plugins.setdefault("feed", {})
        feed_cfg["path"] = hexo_cfg["feed"].get("path", "atom.xml")

    (hugo_dir / "config/_default/params.yaml").write_text(
        yaml.safe_dump(params, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    # 3. Migrate posts
    posts_src = hexo_dir / "source/_posts"
    post_count = 0
    if posts_src.exists():
        for md in sorted(posts_src.rglob("*.md")):
            rel = md.relative_to(posts_src)
            dst = hugo_dir / "content/posts" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            converted = normalize_frontmatter(md.read_text(encoding="utf-8"))
            dst.write_text(converted, encoding="utf-8")
            post_count += 1

    # 4. Migrate special pages (bookmarks, essays, friends, masonry, archives, categories, tags)
    source_dir = hexo_dir / "source"
    for item in source_dir.iterdir():
        if not item.is_dir() or item.name.startswith("_") or item.name in ("images", "audio", "js", "css"):
            continue
        index_md = item / "index.md"
        if index_md.exists():
            raw = index_md.read_text(encoding="utf-8")
            m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$", raw)
            if m:
                fm = yaml.safe_load(m.group(1)) or {}
                body = m.group(2)
                tmpl = fm.get("template") or fm.get("type") or item.name
                fm["template"] = tmpl
                if item.name in ("categories", "tags"):
                    # Keep taxonomy pages under content/<name>/_index.md
                    dst = hugo_dir / "content" / item.name / "_index.md"
                else:
                    dst = hugo_dir / "content" / item.name / "index.md"
                dst.parent.mkdir(parents=True, exist_ok=True)
                dumped = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False).strip()
                dst.write_text(f"---\n{dumped}\n---\n{body}", encoding="utf-8")

    # Ensure archives page exists
    archives_md = hugo_dir / "content/archives/index.md"
    if not archives_md.exists():
        archives_md.parent.mkdir(parents=True, exist_ok=True)
        archives_md.write_text(
            "---\ntitle: 归档\ntemplate: archives\nlayout: archives\n---\n",
            encoding="utf-8",
        )

    # 5. Migrate _data/*.yml -> data/*.yml
    data_src = hexo_dir / "source/_data"
    if data_src.exists():
        for f in data_src.glob("*.y*ml"):
            shutil.copy2(f, hugo_dir / "data" / f.name)

    # 6. Copy static assets (images, optionally audio)
    for asset_dir in ("images", "audio"):
        if asset_dir == "audio" and not copy_audio:
            continue
        src_a = source_dir / asset_dir
        dst_a = hugo_dir / "static" / asset_dir
        if src_a.exists():
            shutil.copytree(src_a, dst_a, dirs_exist_ok=True)

    print(f"Migration complete: {post_count} posts -> {hugo_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate Hexo Redefine blog to Hugo Redefine.")
    parser.add_argument("hexo_dir", type=Path, help="Path to Hexo blog root")
    parser.add_argument("hugo_dir", type=Path, help="Path to target Hugo blog root")
    parser.add_argument("--theme", default="hugo-theme-redefine", help="Theme folder name")
    parser.add_argument("--skip-audio", action="store_true", help="Skip copying source/audio")
    args = parser.parse_args()
    migrate(args.hexo_dir.resolve(), args.hugo_dir.resolve(), theme_name=args.theme, copy_audio=not args.skip_audio)
