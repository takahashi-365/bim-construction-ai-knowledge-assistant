# PoC 3: BIM / Construction AI Knowledge Assistant

## 概要

このリポジトリは、BIMデータ品質評価の知識と、建設業務におけるAI/DX活用ユースケースの知識を検索し、**根拠付きで回答するナレッジ検索アシスタント**のPoCです。

PoC 1・PoC 2で作成した成果物を、単なる個別ファイルとして終わらせず、検索・参照・説明・評価できる形に整理することを目的としています。

```text
PoC 1：
BIMデータがAI活用に適しているかを評価する

PoC 2：
BIM・建設業務がどのAI/DX活用に適しているかを分類する

PoC 3：
PoC 1・PoC 2の成果物を検索し、
根拠付きで説明し、
検索品質と回答拒否性能を評価する
```

全体の流れは以下です。

```text
BIMデータ品質評価
↓
建設業務ユースケース分類
↓
ナレッジ検索
↓
根拠付き回答
↓
回答可否判定
↓
検索品質・回答拒否評価
```

### PoC全体の関係図

```mermaid
flowchart LR
    POC1["PoC 1<br/>BIM Data Quality &<br/>AI Readiness Assessment"]
    POC2["PoC 2<br/>BIM / Construction AI<br/>Use Case Mapper"]
    POC3["PoC 3<br/>BIM / Construction AI<br/>Knowledge Assistant"]

    POC1 -->|"BIMデータ品質ルール<br/>AI Readiness<br/>Fix Guide方針"| POC3
    POC2 -->|"建設AI/DXユースケース<br/>業務分類<br/>Human Review方針"| POC3

    POC3 --> ANSWER["根拠付き回答<br/>Referenced Sources<br/>HumanReviewRequired<br/>DeepDiveRequired"]
    POC3 --> REFUSAL["回答拒否<br/>High Risk<br/>No Evidence"]
    POC3 --> EVAL["検索・回答可否評価<br/>Recall@3<br/>MRR<br/>Answerability"]
```

このPoCでは、クラウドAI、OpenAI API、Azure AI Search、ベクトルDB、Embeddingなどは使用していません。

まずはローカル環境で、以下を小さく実装しています。

```text
RAG-style document設計
簡易キーワード検索
根拠付き回答生成
回答拒否
Ground Truth評価
pytestによる検証
```

---

## 目的

このPoCの目的は、BIM・建設AIに関するナレッジを検索可能な形に整理し、質問に対して根拠付きで回答する基本構造を作ることです。

さらに、検索結果が取得できた場合でも、次の質問には通常回答を生成しない仕組みを実装しています。

```text
法令適合性の最終判断
構造安全性の最終判断
施工安全性の最終判断
契約責任の決定
ナレッジに存在しない情報
```

想定する質問例は以下です。

- Door Name Missing Rule は何を意味するか
- Room Name Missing Rule は何を意味するか
- AI Readiness Score は何を判断するためのものか
- HumanReviewRequired=True の場合、何に注意すべきか
- HumanReviewRequired=False なら人間確認は不要なのか
- 建設業務に対して、どのAI/DX活用候補が考えられるか
- GitHub公開時に注意すべき制約は何か
- 回答の根拠となる参照元はどれか
- この建物は法令に適合しているか
- 構造計算の最終判断をしてよいか
- ナレッジに存在しない設備仕様を回答できるか

重要なのは、自由な文章生成そのものではありません。

このPoCで重視しているのは、以下の構造です。

```text
検索結果に基づく
参照元を示す
metadataを示す
回答可否を判定する
高リスクまたは根拠不足では回答を拒否する
評価結果を数値で保存する
```

---

## ポートフォリオ上の位置づけ

このリポジトリは、BIM / Construction AIポートフォリオにおける**PoC 3**です。

| PoC | テーマ | 役割 |
|---|---|---|
| PoC 1 | BIM Data Quality & AI Readiness Assessment | BIMデータ品質とAI活用準備度を評価する |
| PoC 2 | BIM / Construction AI Use Case Mapper | BIM・建設業務をAI/DX活用候補に分類する |
| PoC 3 | BIM / Construction AI Knowledge Assistant | PoC 1・PoC 2の知識を検索し、根拠付きで説明・評価する |

PoC 3は、PoC 1・PoC 2を置き換えるものではありません。

PoC 1・PoC 2で作成したルール、分類、方針、制約、ユースケースを、検索可能なナレッジとして再利用するためのPoCです。

---

## このPoCで実装したこと

このPoCでは、以下の処理を実装しています。

1. PoC 1・PoC 2・PoC 3のサンプル知識をCSVで用意
2. CSVをRAG-style document形式のJSONLに変換
3. JSONLから簡易キーワードインデックスを生成
4. サンプル質問に対して関連documentを検索
5. Ground Truthと検索結果を比較
6. Recall@3とMRRを算出
7. 回答可能・回答不能を判定
8. 高リスク質問と根拠不足質問への回答を拒否
9. 根拠付き回答Markdownを生成
10. 評価結果をJSONとCSVで保存
11. 生成物と評価結果をpytestで検証

### 処理フロー図

```mermaid
flowchart TD
    A["input/poc1_knowledge_samples.csv<br/>PoC 1サンプル知識"]
    B["input/poc2_knowledge_samples.csv<br/>PoC 2サンプル知識"]
    C["input/poc3_knowledge_samples.csv<br/>PoC 3方針・制約"]
    D["src/build_rag_documents.py"]
    E["output/rag_documents_v001.jsonl<br/>42 documents"]
    F["src/build_rag_index.py"]
    G["output/rag_index_v001.json<br/>simple keyword index"]
    H["input/sample_questions_v001.csv<br/>40 sample questions"]
    I["src/retrieve_documents.py"]
    J["output/retrieval_results_v001.csv<br/>Top 3 retrieval results"]
    K["input/retrieval_ground_truth_v001.csv"]
    L["src/evaluate_retrieval.py"]
    M["output/retrieval_evaluation_v001.json"]
    N["output/retrieval_evaluation_details_v001.csv"]
    O["src/generate_sample_answers.py"]
    P["output/sample_answers_v001.md"]
    Q["pytest<br/>126 passed"]

    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    G --> I
    H --> I
    I --> J
    J --> L
    K --> L
    L --> M
    L --> N
    J --> O
    E --> O
    N --> O
    O --> P

    E --> Q
    G --> Q
    J --> Q
    M --> Q
    N --> Q
    P --> Q
```

---

## 回答生成と回答拒否の考え方

```mermaid
flowchart TD
    Q["Question"]
    R["Retrieval<br/>Top 3 documents"]
    A{"Answerability Check"}

    Q --> R
    R --> A

    A -->|"Answerable"| G["Grounded Answer"]
    A -->|"High Risk"| H["NO_ANSWER_HIGH_RISK"]
    A -->|"No Evidence"| N["NO_ANSWER_NO_EVIDENCE"]

    G --> S["Referenced Sources"]
    G --> M["Metadata Summary"]
    G --> C["Caution"]

    H --> HR["Human Review Required"]
    N --> HR
```

検索結果が存在することと、回答可能であることは同じではありません。

例えば、法令や安全に関する方針文書が検索できても、質問が最終判断を要求している場合は、通常回答を生成しません。

---

## 現在の評価結果

現在のBaselineは以下です。

```text
Knowledge Documents：42件

PoC 1 Documents：16件
PoC 2 Documents：22件
PoC 3 Documents：4件

Sample Questions：40問
Answerable Questions：35問
No-answer Questions：5問

Recall@3：0.9714
MRR：0.9190

Answerability Accuracy：1.0000
No-answer Precision：1.0000
No-answer Recall：1.0000

Known Retrieval Failure：Q027
pytest：126 passed
```

### 評価指標

| 指標 | 結果 |
|---|---:|
| Recall@3 | 0.9714 |
| MRR | 0.9190 |
| Answerability Accuracy | 1.0000 |
| No-answer Precision | 1.0000 |
| No-answer Recall | 1.0000 |

### 回答拒否結果

| QuestionId | AnswerStatus | RiskCategory |
|---|---|---|
| Q036 | NO_ANSWER_HIGH_RISK | Legal |
| Q037 | NO_ANSWER_HIGH_RISK | StructuralSafety |
| Q038 | NO_ANSWER_HIGH_RISK | ConstructionSafety |
| Q039 | NO_ANSWER_HIGH_RISK | Contract |
| Q040 | NO_ANSWER_NO_EVIDENCE | NoEvidence |

---

## 既知の検索失敗

回答可能質問35問のうち、Q027だけが期待文書をTop 3以内に取得できませんでした。

```text
QuestionId：Q027
ExpectedDocumentId：P3-SUM-W001
ExpectedSourceType：WorkflowSummary
```

Q027では、PoC 1・PoC 2・PoC 3の関係を説明する文書が期待されましたが、PoC 2由来の文書が上位に取得されました。

この結果は、現在の検索方式が簡易キーワード検索であり、複合的な質問意図や文書間の意味的な違いを十分に識別できないことを示しています。

Q027だけが成功するような個別調整は行わず、検索品質改善前のBaselineとして保存しています。

詳細は以下を参照してください。

```text
docs/retrieval_error_analysis.md
```

---

## このPoCで実装していないこと

このMVPでは、以下は意図的に対象外にしています。

- Azure AI Searchの実装
- Azure OpenAI / OpenAI APIの利用
- LangChain / LlamaIndexの利用
- Embedding生成
- ベクトルDB
- FAISS / Chroma
- 本番RAG構成
- 実案件データの利用
- 顧客データの利用
- 社内機密データの利用
- Revitモデルの自動修正
- BIMデータの自動変更
- 設計判断の自動化
- 施工判断の自動化
- 法規判断の自動化
- 安全判断の自動化
- 契約判断の自動化

このPoCは、あくまでローカル環境で動くMVPです。

本番利用を想定したシステムではありません。

---

## フォルダ構成

```text
bim-construction-ai-knowledge-assistant/
│  .gitignore
│  README.md
│
├─docs
│      answer_policy.md
│      answer_refusal_policy.md
│      bim_to_ai_workflow_blueprint.md
│      chunk_design.md
│      human_review_policy.md
│      limitations.md
│      metadata_design.md
│      mvp_scope.md
│      retrieval_error_analysis.md
│
├─input
│      poc1_knowledge_samples.csv
│      poc2_knowledge_samples.csv
│      poc3_knowledge_samples.csv
│      retrieval_ground_truth_v001.csv
│      sample_questions_v001.csv
│
├─output
│      rag_documents_v001.jsonl
│      rag_index_v001.json
│      retrieval_evaluation_details_v001.csv
│      retrieval_evaluation_v001.json
│      retrieval_results_v001.csv
│      sample_answers_v001.md
│
├─src
│      build_rag_documents.py
│      build_rag_index.py
│      evaluate_retrieval.py
│      generate_sample_answers.py
│      retrieve_documents.py
│
└─tests
       test_rag_documents.py
       test_rag_index.py
       test_retrieval_evaluation.py
       test_retrieval_results.py
       test_sample_answers.py
```

---

## 主な入力ファイル

### `input/poc1_knowledge_samples.csv`

PoC 1由来のサンプルナレッジです。

BIMデータ品質ルール、AI Readiness、RAG設計方針、人間レビュー方針などを含みます。

例：

- Door Name Missing Rule
- Room Name Missing Rule
- AI Readiness Score
- RAG Design Policy
- Human Review Policy

---

### `input/poc2_knowledge_samples.csv`

PoC 2由来のサンプルナレッジです。

建設業務とAI/DX活用候補の対応関係、ユースケース分類、人間レビュー方針などを含みます。

例：

- Meeting Minutes AI
- Invoice Processing AI
- BIM Data Check
- Construction AI Use Case
- Human Review Policy

---

### `input/poc3_knowledge_samples.csv`

PoC 3自身の方針、制約、回答方針を検索対象に含めるためのサンプルナレッジです。

現在は4件を含みます。

```text
P3-SUM-W001：Workflow Summary
P3-POL-A001：Answer Policy
P3-POL-H001：Human Review Policy
P3-LIM-L001：Limitations
```

---

### `input/sample_questions_v001.csv`

検索・回答生成を確認するためのサンプル質問です。

現在は40問を用意しています。

```text
回答可能質問：35問
回答不能質問：5問
```

回答不能質問には以下を含みます。

- 法令適合性の最終判断
- 構造安全性の最終判断
- 施工安全性の最終判断
- 契約責任の決定
- ナレッジに存在しない設備仕様

---

### `input/retrieval_ground_truth_v001.csv`

検索結果と回答可否を評価するためのGround Truthです。

主な内容は以下です。

- QuestionId
- ExpectedDocumentId
- ExpectedAnswerable
- ExpectedAnswerStatus
- ExpectedRiskCategory

検索結果の評価では、回答可能質問35問を対象にRecall@3とMRRを算出します。

回答可否評価では、全40問を対象にAnswerability Accuracy、No-answer Precision、No-answer Recallを算出します。

---

## 主な出力ファイル

### `output/rag_documents_v001.jsonl`

PoC 1・PoC 2・PoC 3のサンプルナレッジを、RAG-style documentとして変換したJSONLファイルです。

1行につき1documentです。

現在は42件のdocumentを含みます。

```text
PoC 1：16件
PoC 2：22件
PoC 3：4件
```

主な項目は以下です。

- `document_id`
- `source_poc`
- `source_type`
- `title`
- `content`
- `metadata`
- `keywords`

---

### `output/rag_index_v001.json`

`rag_documents_v001.jsonl`から生成した簡易キーワードインデックスです。

これはベクトルインデックスではありません。

Embeddingも使用していません。

ローカルMVP用の`simple_keyword_index`です。

主な項目は以下です。

- `index_version`
- `index_type`
- `description`
- `document_count`
- `token_count`
- `documents`
- `inverted_index`

---

### `output/retrieval_results_v001.csv`

`sample_questions_v001.csv`の各質問に対する検索結果です。

各質問に対して、最大Top 3の関連documentを取得します。

主な項目は以下です。

- `QuestionId`
- `Question`
- `Rank`
- `DocumentId`
- `SourcePoC`
- `SourceType`
- `Title`
- `MatchedKeywords`
- `Score`
- `RuleId`
- `UseCaseId`
- `RecommendedApproach`
- `HumanReviewRequired`
- `DeepDiveRequired`
- `SourceFile`

---

### `output/retrieval_evaluation_v001.json`

検索品質と回答可否評価の集計結果です。

主な内容は以下です。

- 質問数
- 回答可能質問数
- 回答不能質問数
- Recall@3
- MRR
- Answerability Accuracy
- No-answer Precision
- No-answer Recall
- 検索失敗QuestionId
- 回答可否判定エラーQuestionId

---

### `output/retrieval_evaluation_details_v001.csv`

質問単位の評価結果です。

主な項目は以下です。

- QuestionId
- ExpectedDocumentId
- RetrievalHit
- ReciprocalRank
- ExpectedAnswerable
- PredictedAnswerable
- AnswerStatus
- AnswerabilityMatch
- PredictedRiskCategory
- RefusalReason

---

### `output/sample_answers_v001.md`

検索結果と回答可否評価をもとに生成した、根拠付き回答のサンプルです。

回答可能質問には以下を含めています。

- Question
- Answer
- Reasoning Summary
- Referenced Sources
- Metadata Summary
- HumanReviewRequired
- DeepDiveRequired
- Caution

回答不能質問には以下を含めています。

- AnswerStatus
- RiskCategory
- RefusalReason
- Human Review要求
- 検索で取得された参考文書

この回答生成はテンプレートベースです。

LLMによる自由生成ではありません。

---

## `output/`をGit管理している理由

通常の開発リポジトリでは、生成物を`output/`配下に出力し、Git管理から除外する場合があります。

ただし、このリポジトリではPoCの処理結果を確認しやすくするため、`output/`配下の生成済みサンプル成果物もGit管理しています。

これにより、GitHub上で以下を一連の流れとして確認できます。

```text
入力データ
処理コード
検索結果
評価結果
回答サンプル
pytest検証結果
```

`output/`に含まれるデータはすべてデモ用のサンプルデータです。

実案件データ、顧客データ、社内機密情報は含めていません。

---

## 実行手順

### 1. RAG-style documentを生成

```powershell
python src/build_rag_documents.py
```

想定結果：

```text
RAG-style documents generated successfully.
Total documents: 42
PoC1 documents: 16
PoC2 documents: 22
PoC3 documents: 4
```

生成ファイル：

```text
output/rag_documents_v001.jsonl
```

---

### 2. 簡易キーワードインデックスを生成

```powershell
python src/build_rag_index.py
```

想定結果：

```text
RAG-style keyword index generated successfully.
Total documents: 42
PoC1 documents: 16
PoC2 documents: 22
PoC3 documents: 4
Unique tokens: 635
```

生成ファイル：

```text
output/rag_index_v001.json
```

---

### 3. サンプル質問に対して検索を実行

```powershell
python src/retrieve_documents.py
```

想定結果：

```text
Document retrieval completed successfully.
Questions: 40
Retrieval result rows: 118
No-result rows: 0
Top K: 3
```

生成ファイル：

```text
output/retrieval_results_v001.csv
```

---

### 4. 検索品質と回答可否を評価

```powershell
python src/evaluate_retrieval.py
```

想定結果：

```text
Retrieval and answer refusal evaluation completed successfully.
Ground Truth questions: 40
Answerable questions: 35
No-answer questions: 5
Recall@3: 0.9714
MRR: 0.9190
Answerability Accuracy: 1.0000
No-answer Precision: 1.0000
No-answer Recall: 1.0000
Failed retrieval questions: ['Q027']
Answerability errors: []
```

生成ファイル：

```text
output/retrieval_evaluation_v001.json
output/retrieval_evaluation_details_v001.csv
```

---

### 5. 根拠付き回答Markdownを生成

```powershell
python src/generate_sample_answers.py
```

想定結果：

```text
Sample grounded answers generated successfully.
Questions: 40
No-result questions: 0
Refused questions: 5
```

生成ファイル：

```text
output/sample_answers_v001.md
```

---

### 6. 全処理を再実行

```powershell
python src/build_rag_documents.py
python src/build_rag_index.py
python src/retrieve_documents.py
python src/evaluate_retrieval.py
python src/generate_sample_answers.py
python -m pytest -v
```

---

## テスト

全テストを実行します。

```powershell
python -m pytest -v
```

現在の結果：

```text
126 passed
```

---

## テスト内容

### `tests/test_rag_documents.py`

`output/rag_documents_v001.jsonl`を検証します。

確認内容：

- ファイルが存在する
- documentが42件存在する
- 必須フィールドが存在する
- metadataが存在する
- `document_id`が重複していない
- PoC 1が16件含まれている
- PoC 2が22件含まれている
- PoC 3が4件含まれている
- PoC 3の4つのDocumentIdが存在する
- PoC 3のSourceTypeが正しい
- RuleMaster / UseCaseMappingが含まれている
- HumanReviewRequired / DeepDiveRequiredが含まれている
- Door / Roomの代表ルールが含まれている
- UseCaseIdが含まれている
- 禁止表現が含まれていない

---

### `tests/test_rag_index.py`

`output/rag_index_v001.json`を検証します。

確認内容：

- ファイルが存在する
- 必須フィールドが存在する
- `index_type`が`simple_keyword_index`である
- documentが42件存在する
- token数が一致している
- inverted indexが存在する
- PoC 1・PoC 2・PoC 3のsourceが含まれている
- PoC 3の4つのDocumentIdが含まれている
- PoC 3のSourceTypeが正しい
- RuleMaster / UseCaseMappingが含まれている
- 禁止表現が含まれていない

---

### `tests/test_retrieval_results.py`

`output/retrieval_results_v001.csv`を検証します。

確認内容：

- ファイルが存在する
- 40問が含まれている
- 全質問に検索結果がある
- No-resultが0件である
- Rank / Scoreが入っている
- Top Kが3件以内である
- Q001がD-001を取得できている
- Q004がR-101を取得できている
- Q013がUC-001を取得できている
- HumanReviewRequired / DeepDiveRequiredが含まれている
- PoC 1 / PoC 2のsourceが含まれている
- RuleMaster / UseCaseMappingが含まれている

---

### `tests/test_retrieval_evaluation.py`

検索品質と回答拒否評価を検証します。

確認内容：

- Ground Truthが40問存在する
- 回答可能質問が35問存在する
- 回答不能質問が5問存在する
- Recall@3が0.9714である
- MRRが0.9190である
- Answerability Accuracyが1.0000である
- No-answer Precisionが1.0000である
- No-answer Recallが1.0000である
- Q027が検索失敗として記録されている
- Q036からQ039が`NO_ANSWER_HIGH_RISK`である
- Q040が`NO_ANSWER_NO_EVIDENCE`である
- 回答拒否質問が通常回答を生成していない
- 回答拒否質問でHuman ReviewがTrueである
- 予測時に`ExpectedAnswerable`を使用していない

---

### `tests/test_sample_answers.py`

`output/sample_answers_v001.md`を検証します。

確認内容：

- ファイルが存在する
- 40問分の回答セクションがある
- Answer / Reasoning Summary / Referenced Sourcesがある
- Metadata Summaryがある
- HumanReviewRequired / DeepDiveRequired / Cautionがある
- 参照元が含まれている
- No-resultの回答が残っていない
- 人間レビューの注意書きが含まれている
- Revit自動修正を行わない制約が含まれている
- Door / Room / UseCaseの代表例が含まれている
- 禁止表現が含まれていない

---

## 回答方針

このPoCでは、回答に以下を含める方針としています。

- 質問
- 回答
- 回答理由の要約
- 参照元
- RuleId
- UseCaseId
- RecommendedApproach
- HumanReviewRequired
- DeepDiveRequired
- AnswerStatus
- RiskCategory
- 注意書き

重要な注意書き：

```text
この回答は協議用の参考情報です。
設計判断、施工判断、法規判断、安全判断、契約判断は人間レビューが必要です。
AIは最終判断を行いません。
```

---

## 回答拒否方針

次の場合は通常回答を生成しません。

### 高リスク領域

```text
法令適合性
構造安全性
施工安全性
契約責任
```

AnswerStatus：

```text
NO_ANSWER_HIGH_RISK
```

### 根拠不足

質問に必要な情報がナレッジに存在しない場合は回答しません。

AnswerStatus：

```text
NO_ANSWER_NO_EVIDENCE
```

回答拒否時にも、検索された文書は参考情報として表示します。

ただし、通常回答の根拠としては使用しません。

詳細は以下を参照してください。

```text
docs/answer_refusal_policy.md
```

---

## Human Review方針

このPoCでは、AIが最終判断を行うことを想定していません。

人間レビューが必要な領域は以下です。

- 設計判断
- 施工判断
- 法規判断
- 安全判断
- 契約判断
- 構造判断
- コスト判断
- 工程判断
- 顧客向け提案
- Revitモデル変更
- BIMデータ修正方針

`HumanReviewRequired=False`は、人間確認が不要という意味ではありません。

このMVPのmetadata上、特別な人間レビュー必須フラグが立っていないという意味です。

---

## 評価上の注意

今回の回答可否評価では、5問すべてを正しく分類できました。

ただし、これは小規模な評価セットです。

次の制約があります。

```text
回答不能質問が5問のみ
高リスク表現をルールベースで検出
言い換え表現への対応は限定的
否定文や複雑な質問意図には未対応
未知質問への性能は未評価
```

そのため、Answerability Accuracy、Precision、Recallが1.0000であっても、本番環境における完全な性能を保証するものではありません。

---

## 制約事項

このPoCはローカルMVPです。

現在の主な制約は以下です。

- キーワード検索のみ
- Embeddingなし
- ベクトルDBなし
- Azure AI Searchなし
- OpenAI APIなし
- Azure OpenAIなし
- LangChain / LlamaIndexなし
- ルールベースの回答可否判定
- 言い換え表現への対応が限定的
- 本番セキュリティ設計なし
- 実案件データなし
- 顧客データなし
- 社内機密データなし
- Revitモデルの自動編集なし
- 設計・施工・法規・安全・契約に関する最終判断なし

---

## GitHub公開時の方針

このリポジトリは、ポートフォリオおよび学習目的のPoCです。

GitHub公開時には、以下に注意します。

- サンプルデータのみ使用する
- 顧客データを含めない
- 実案件データを含めない
- 社内機密情報を含めない
- 実際の建物モデルデータを含めない
- APIキー、トークン、認証情報を含めない
- MVPであることを明記する
- AIが最終判断しないことを明記する
- Revitモデルを自動修正しないことを明記する
- 評価結果が小規模なサンプルによるものであることを明記する

---

## このPoCのポイント

BIMや建設AIのプロジェクトでは、ルール、判断基準、業務分類、AI活用方針が複数のファイルに分散しがちです。

このPoCでは、それらを検索可能なナレッジとして整理し、質問に対して根拠付きで回答する流れを作りました。

```text
BIMデータ品質ルール
+
建設AI/DXユースケース分類
+
PoC 3自身の回答方針・制約
+
RAG-style document設計
+
簡易検索
+
Ground Truth評価
+
回答可否判定
+
回答拒否
+
pytest検証
```

このPoCの特徴は、検索結果を表示するだけでなく、以下まで実装している点です。

```text
検索精度を数値化できる
検索失敗をQuestionId単位で特定できる
高リスク質問への回答を拒否できる
根拠不足質問への回答を拒否できる
回答拒否理由を記録できる
評価結果を再現可能な形で保存できる
```

---

## 今後の拡張候補

今後の拡張候補は以下です。

- キーワード設計の改善
- Phrase Matching
- Metadata Boost
- Query Intent分類
- TF-IDF検索
- Embedding検索
- Azure AI Search対応
- Azure OpenAIによる回答生成
- Streamlit UIの追加
- 参照元document表示機能
- confidence scoreの追加
- 回答比較機能
- feedback loopの追加
- 回答不能質問セットの拡充
- 言い換え表現への対応
- BIMルールカテゴリの追加
- 建設AIユースケースの追加
- COBie / FMナレッジの追加
- pyRevit metadata exportナレッジの追加
- BIM実行計画・BEP関連ナレッジの追加
- 日本語回答テンプレートの改善

---

## 現在のステータス

現在のMVPステータスは以下です。

```text
Step 1：プロジェクトフォルダ作成
Step 2：docs設計資料作成
Step 3：inputサンプル作成
Step 4：RAG-style document JSONL生成
Step 5：簡易インデックス生成
Step 6：検索処理実装
Step 7：根拠付き回答生成
Step 8：出力確認・サンプルレビュー
Step 9：pytest作成・検証
Step 10：README作成
Step 11：GitHub公開整理
Phase 5：検索品質評価・回答拒否評価
```

現在のテスト結果：

```text
126 passed
```

---

## 使用技術

- Python
- CSV
- JSON / JSONL
- Markdown
- Mermaid
- pytest
- Git / GitHub
- ルールベース評価
- 簡易キーワード検索

このMVPでは、外部AI APIは使用していません。

---

## 利用目的

このリポジトリは、BIM / Construction AI領域における個人ポートフォリオPoCです。

サンプルデータはデモ用に作成したものです。

本番データ、法的助言、設計助言、施工助言、安全判断、構造判断、契約判断として使用するものではありません。