# post2ollama

Ollama のモデルを使って、文章の校正・要約・創作を行う CLI ツールです。

## セットアップ

Python と [uv](https://docs.astral.sh/uv/) を用意し、リポジトリのルートで依存関係を同期します。

```sh
uv sync
```

Ollama が起動していることを確認してください。接続先の既定値は
`http://localhost:11434/api/generate` です。別のホストを使う場合は
`POST2OLLAMA_API_URL` 環境変数、または各コマンドの `--api-url` で指定できます。

## Modelfiles
- [Modelfile.checker](Modelfiles/Modelfile.checker) 校正用
- [Modelfile.summarizer](Modelfiles/Modelfile.summarizer) 要約用
- [Modelfile.novelist](Modelfiles/Modelfile.novelist) 創作用

## モデルの作成

Ollama のモデル名はコマンドの既定値と合わせています。

```
ollama create my-checker -f Modelfiles/Modelfile.checker
ollama create my-summarizer -f Modelfiles/Modelfile.summerizer
ollama create my-novelist -f Modelfiles/Modelfile.novelist
```

## 使い方

`input/` 内の `.txt` と `.md` ファイルを処理し、結果を `output/` に保存します。
出力先やモデルはオプションで変更できます。

```sh
# 校正: input/<name>_check.md を output/ に作成
uv run post2ollama check

# 要約: input/<name>_summary.md を output/ に作成
uv run post2ollama summarize

# 入力ディレクトリのファイルに加えて、指定ファイルも校正
uv run post2ollama check --input-dir drafts --input-file chapter.md

# prompts.txt の各行をプロンプトとして創作
uv run post2ollama write --input-file prompts.txt

# 接続先、モデル、出力先を指定
uv run post2ollama summarize \
  --api-url http://ollama-host:11434/api/generate \
  --model my-summarizer \
  --output-dir summaries
```

`write` の入力ファイルは必須で、1行を1つのプロンプトとして扱います。
`--prompt` を指定すると、そのプロンプトもファイルの内容の後に追加で実行します。
オプション一覧は `uv run post2ollama --help` と
`uv run post2ollama <command> --help` で確認できます。

## 調整の目安
以下のように教えてもらった。
- なんか退屈、同じ展開ばっかり → temperatureを0.95に上げる、top_kを80に
- 途中で設定が崩壊する、キャラが増えすぎる → temperatureを0.8に下げる、num_ctxを大きくする
- 同じフレーズを繰り返す → repeat_penaltyを1.15まで上げる
- e4bだと、最初にあらすじだけ作らせて、それを渡して本文を書かせる2段階にすると、長編でも崩れにくいです。1回で全部書かせると、後半で疲れて雑になりますw