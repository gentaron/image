<div align="center">

# EDU Image

**Eternal Dominion Universe — Character Artwork Repository**

[English](#english) · [日本語](#日本語)

</div>

[![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)]()

---

## 日本語

### 概要

EDU Image は Eternal Dominion Universe（EDU）のキャラクターポートレートを集中管理する画像アセットリポジトリ。全 EDU サイトで共有されるキャラクター画像の単一情報源（Single Source of Truth）として機能する。

### EDUText 名簿との対応

キャラクター名簿の正本は [gentaron/edutext](https://github.com/gentaron/edutext) の `character-names_EN.txt`（C001〜、1874 人）。画像はこの ID に紐づけて管理する。

| ファイル | 役割 |
| --- | --- |
| `portrait-links.json` | 手で管理する対応表。PNG → `edutextId` と状態 |
| `characters.json` | 生成物。各画像の URL・ID・正式名（英/日）・区分、`byEdutextId`（ID → ファイル名） |
| `COVERAGE.md` | 生成物。区分ごとのカバー率、ID 未確定の画像、画像のない主要キャスト |
| `scripts/sync_edutext.py` | 名簿を読んで上の 2 ファイルを作り直す／`--check` で検証 |

状態（`status`）は 4 種類:

- `linked` — EDUText の ID に紐づけ済み（1 ID につき 1 枚）
- `needs-decision` — 候補が複数あり、どの人物か決める必要がある
- `not-in-edutext` — 物語には出るが名簿にまだ ID がない人物。edu 側にローカルID（`W0001` など）があれば `eduLocalId` に記録する
- `creature` — 敵・クリーチャーなど、人物名簿の対象外

```bash
# edutext を隣に clone しておく（非公開リポジトリ）
python3 scripts/sync_edutext.py --edutext ../edutext          # characters.json / COVERAGE.md を更新
python3 scripts/sync_edutext.py --edutext ../edutext --check  # 未登録の PNG・存在しない ID・重複・生成物のずれを検出
python3 scripts/sync_edutext.py --check --offline             # edutext なしでできる範囲だけ検証
```

GitHub Actions（`.github/workflows/portraits.yml`）は push のたびにオフライン検証を実行する。リポジトリの Secret に edutext を読めるトークンを `EDUTEXT_TOKEN` として登録すると、名簿と突き合わせる完全な検証も行う。

### ファイル命名規則

- **既存ファイル名は変えない**: edu・laylaland などが URL で直接参照しているため
- **新規の人物画像**: `C{ID}{PascalCase名}.png`（例: `C187ChenMingche.png`）。ID の接頭辞は `edutextId` と一致している必要がある（`--check` が確認）
- **名簿外の人物・クリーチャー**: PascalCase 名（例: `VoidKing.png`）
- **フォーマット**: PNG、400x400px 以上推奨

### 利用方法

他リポジトリからの参照例（laylaland `about.html`）:

```html
<img src="https://raw.githubusercontent.com/gentaron/image/main/LaylaVirelNova.png" alt="Layla" />
```

### Contributing

新しいキャラクター画像を追加する場合：

1. PNG ファイルを準備（400x400px 以上推奨）
2. 上の命名規則でファイル名を付ける（人物なら `C{ID}{名前}.png`）
3. `portrait-links.json` に 1 行追加し、`scripts/sync_edutext.py` を実行
4. `--check` が通ることを確かめて `main` ブランチにコミット
5. [gentaron/edu](https://github.com/gentaron/edu) の Wiki データ等で参照を追加

---

## English

### Overview

EDU Image is the centralized image asset repository for character portraits in the Eternal Dominion Universe (EDU). It serves as the single source of truth for character artwork shared across all EDU sites.

### Mapping to the EDUText directory

The canonical character list is `character-names_EN.txt` in [gentaron/edutext](https://github.com/gentaron/edutext) (IDs C001+, 1874 people). Every PNG is classified in `portrait-links.json`; `scripts/sync_edutext.py` generates `characters.json` (URL, ID, formal EN/JA names, `byEdutextId` lookup) and `COVERAGE.md`. Run it with `--check` to catch unlisted PNGs, unknown or duplicate IDs, and stale outputs.

Statuses: `linked`, `needs-decision`, `not-in-edutext` (with `eduLocalId` when edu has a local W-ID), `creature`.

CI (`.github/workflows/portraits.yml`) runs `--check --offline` on every push; set an `EDUTEXT_TOKEN` secret with read access to gentaron/edutext to also run the full check.

### Naming Convention

- **Never rename existing files** — consumers reference them by URL.
- **New character portraits**: `C{ID}{PascalCaseName}.png` (e.g. `C187ChenMingche.png`); the prefix must match `edutextId`.
- **Non-directory people and creatures**: PascalCase name (e.g. `VoidKing.png`).
- **Format**: PNG, 400x400px+ recommended.

### Consumers

- [gentaron/laylaland](https://github.com/gentaron/laylaland) — Character profiles and gallery
- [gentaron/eurekaspace](https://github.com/gentaron/eurekaspace) — Character gallery (local copy)
- [gentaron/edu](https://github.com/gentaron/edu) — Main EDU application

---

## Related Repositories

| Repo | Description |
|------|-------------|
| [gentaron/edu](https://github.com/gentaron/edu) | Main EDU application |
| [gentaron/edutext](https://github.com/gentaron/edutext) | Story text files |
| [gentaron/laylaland](https://github.com/gentaron/laylaland) | Layla character site (consumer) |
| [gentaron/irisworlds](https://github.com/gentaron/irisworlds) | Iris character site (consumer) |
| [gentaron/eurekaspace](https://github.com/gentaron/eurekaspace) | EDU encyclopedia site |

## License

[MIT](LICENSE)
