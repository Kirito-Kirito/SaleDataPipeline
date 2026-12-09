# 売上・経費データ自動処理パイプライン（CLI）

生の売上CSVファイルを読み込み、データの検証・重複排除、正確な10進演算による集計を行い、複数シート構成のExcelレポートおよびエラー行の監査用CSVファイルを出力するPure Python製のコマンドラインETL・レポート生成パイプラインです。

## 主な機能
- **厳格なデータ検証と重複排除**：必須カラムの存在確認、空欄チェック、ISO形式の日付（`YYYY-MM-DD`）、正の整数の数量、非負の有限な `Decimal` 型単価を検証し、重複した `transaction_id` を除外します。
- **監査しやすいエラーハンドリング**：不正なデータ行があっても処理を停止（クラッシュ）させず、行番号と具体的なエラー理由を記録したうえで `output/rejected_rows.csv` に出力します。
- **正確な金額・数値集計**：浮動小数点数の丸め誤差を防ぐため `decimal.Decimal` を使用し、全体の合計値および**カテゴリ別**・**チャネル別**・**月別（`YYYY-MM`）**の内訳を算出します。
- **複数シート構成のExcelレポート出力**：整形済みの `Summary` シートと `Valid Transactions` シートを含む `output/sales_report.xlsx` を自動生成します。
- **デュアルロギング**：コンソール画面と `logs/pipeline.log` の両方に構造化ログを出力します。

## プロジェクト構成
```text
sales-data-pipeline/
├── data/raw/             # 入力用の生CSVファイル
├── output/               # 生成されたExcelレポートおよび除外データCSV
├── logs/                 # パイプライン実行ログ
├── src/
│   ├── models.py         # イミュータブルなdataclassおよび処理結果コンテナ
│   ├── logger_config.py  # コンソール・ファイルロガーの設定
│   ├── validator.py      # CSV読み込み、クレンジング、検証、重複排除
│   ├── aggregator.py     # グループ別の集計計算
│   ├── reporter.py       # Excel（.xlsx）および除外CSVの出力処理
│   └── cli.py            # argparseを用いたCLIエントリーポイント
└── tests/
    ├── test_validator.py
    └── test_aggregator.py
```
# セットアップと実行方法
```bash
pip install -r requirements.txt
python -m src.cli --input data/raw/sales_sample.csv
```
# 単体テストの実行
```bash
python -m unittest discover -s tests -v
```