# PocketMark

PocketMark 是一个用 Python 标准库实现的命令行书签管理器：书签保存在本地 JSON 文件里，支持添加、列出、搜索和删除。

这个仓库是「小仓」仓库维护助手的演示种子仓库：项目本身可以运行，同时刻意保留了一些待修问题，issue 里有复现步骤和验收标准。

## 功能

- `add`：添加书签，可写标题和多个标签。
- `list`：列出全部书签，可按标签过滤，支持 `--json` 结构化输出。
- `search`：按标题、URL、标签搜索书签，支持 `--json` 结构化输出。
- `remove`：按 id 删除书签。
- 数据只保存在本地 JSON 文件，不联网。

## 环境与安装

- Python 3.8 或更高版本。
- 不需要安装任何第三方依赖，不需要 `pip install`。

克隆仓库后直接运行：

```bash
git clone https://github.com/ember010322/xiaocang-demo.git
cd xiaocang-demo
python3 --version
python3 -m pocketmark --help
```

## 数据文件

默认数据文件是 `~/.pocketmark/bookmarks.json`，第一次 `add` 时自动创建。

可以用 `--data FILE` 或环境变量 `POCKETMARK_DATA` 指定其他位置，`--data` 优先。`--data` 要写在子命令之前：

```bash
python3 -m pocketmark --data /tmp/bookmarks.json list
POCKETMARK_DATA=/tmp/bookmarks.json python3 -m pocketmark list
```

## 命令示例

### 添加

```bash
python3 -m pocketmark add https://example.com --title "Example" --tag reference
python3 -m pocketmark add https://docs.python.org/3/ --title "Python Docs" --tag python --tag docs
```

`--tag` 可以重复。id 从 1 开始递增，删除后不复用。

### 列出

```bash
python3 -m pocketmark list
python3 -m pocketmark list --tag docs
python3 -m pocketmark list --tag docs --json
```

`--tag TAG` 过滤出 tags 中任意一个标签等于 TAG 的书签，不只看第一个标签。

### 搜索

```bash
python3 -m pocketmark search python
python3 -m pocketmark search "Python Docs"
python3 -m pocketmark search python --json
```

搜索对标题、URL 和标签做子串匹配，大小写不敏感。

### 删除

```bash
python3 -m pocketmark remove 1
```

删除不存在的 id 时，应输出清晰的错误信息并以非 0 退出，不打印 traceback。

## 测试

在仓库根目录运行：

```bash
python3 -m unittest discover -s tests -t . -v
```

预期所有 baseline 测试通过，输出末尾为 `OK`。测试使用临时目录，不会碰默认数据文件。

## 已知边界

- 单用户本地工具，没有账号、同步和并发写入锁。
- 没有导入/导出命令；需要备份时可以直接复制 JSON 数据文件。
- `list` / `search` 默认输出纯文本，加 `--json` 时输出包含 `id`、`title`、`url`、`tags` 字段的 JSON 数组。
- 标签按字符串精确匹配；搜索是大小写不敏感的子串匹配（见上文）。
- URL 不做格式或可达性校验。
- 数据文件损坏或格式不对时会直接报错，不提供自动修复。

## 项目结构

```text
pocketmark/
  __init__.py    包信息
  __main__.py    `python3 -m pocketmark` 入口
  cli.py         命令行参数解析与输出
  store.py       JSON 存储与书签操作
tests/
  test_store.py  存储层 baseline 测试
  test_cli.py    命令行 baseline 测试
docs/
  CHANGELOG.md   变更记录
```

已知问题通过 GitHub Issues 跟踪。
