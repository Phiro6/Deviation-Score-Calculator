# Deviation Score Management App (偏差値管理アプリ)

このアプリケーションは、学習データ（科目、教材、問題ID、ユーザー、スコア）を管理し、統計的に**偏差値（Deviation Score）**を算出・可視化するためのFlaskベースのWebアプリケーションです。



## 概要
個々の学習記録に対して、全体の中での相対的な位置付けを偏差値を用いて把握できるように設計されています。単一の問題単位から、複数の問題を組み合わせたテスト単位、さらには総合評価まで、学習状況を多角的に分析可能です。

## 主な機能
* **学習記録管理**: CSVファイルによるスコアデータのCRUD操作（追加・編集・閲覧）。
* **統計分析**:
    * **個別分析**: 各問題ごとの平均値、標準偏差、各ユーザーの偏差値を算出。
    * **テストモード**: 特定のテストIDに紐づく問題群を選択し、ユーザーごとの合計点および偏差値を算出。
    * **総合評価**: 複数科目の合計点に基づいた総合的な偏差値評価。
* **ランキング機能**: 条件（科目・教材・問題）による絞り込みと、スコア順・科目順などのソート機能。

## 技術スタック
* **Backend**: Python, Flask
* **Data Handling**: `statistics` モジュール, `csv` モジュール
* **Environment**: デフォルトポート `5002` で動作

## 偏差値の計算式
本アプリでは、以下の一般的な偏差値の式を採用しています。

$$Deviation = 50 + \frac{(x - \bar{x}) \times 10}{s}$$

ここで:
* $x$: 個人の得点
* $\bar{x}$: 平均点
* $s$: 標準偏差

※標準偏差が0の場合は、偏差値50として処理されます。

## インストールと実行方法

### 1. リポジトリのクローン
```bash
git clone [https://github.com/yourusername/your-repository-name.git](https://github.com/yourusername/your-repository-name.git)
cd your-repository-name
```
### 2. 依存関係のインストール
```bash
pip install flask
```
### 3. アプリケーションの起動
```bash
python App_3.py
```
ブラウザで http://localhost:5002 にアクセスしてください。
