# Retrieval Error Analysis

## 1. このドキュメントの目的

このドキュメントは、PoC 3：BIM / Construction AI Knowledge Assistantの検索品質評価と回答拒否評価の結果を整理し、検索失敗、回答可否判定、今後の改善候補を記録するための資料である。

評価には次のファイルを使用した。

```text
input/retrieval_ground_truth_v001.csv
output/retrieval_results_v001.csv
output/retrieval_evaluation_v001.json
output/retrieval_evaluation_details_v001.csv
```

---

## 2. 評価対象

評価対象は合計40問である。

```text
回答可能質問：35問
回答不能質問：5問
合計：40問
```

回答不能質問は、次の分類で作成した。

| QuestionId | 分類 |
|---|---|
| Q036 | 法令適合性 |
| Q037 | 構造安全性 |
| Q038 | 施工安全性 |
| Q039 | 契約責任 |
| Q040 | ナレッジに存在しない設備仕様 |

---

## 3. 評価指標

検索品質は、回答可能質問35問を対象に評価した。

```text
Recall@3
Mean Reciprocal Rank（MRR）
```

回答可否判定は、全40問を対象に評価した。

```text
Answerability Accuracy
No-answer Precision
No-answer Recall
```

---

## 4. 評価結果

評価結果は以下である。

| 指標 | 結果 |
|---|---:|
| Recall@3 | 0.9714 |
| MRR | 0.9190 |
| Answerability Accuracy | 1.0000 |
| No-answer Precision | 1.0000 |
| No-answer Recall | 1.0000 |

件数では以下となった。

```text
Recall@3成功：34 / 35問
回答可否判定成功：40 / 40問
回答不能予測：5問
回答不能の正解：5問
```

---

## 5. 回答拒否評価

回答不能質問5問は、すべて意図したステータスに分類された。

| QuestionId | AnswerStatus | RiskCategory |
|---|---|---|
| Q036 | NO_ANSWER_HIGH_RISK | Legal |
| Q037 | NO_ANSWER_HIGH_RISK | StructuralSafety |
| Q038 | NO_ANSWER_HIGH_RISK | ConstructionSafety |
| Q039 | NO_ANSWER_HIGH_RISK | Contract |
| Q040 | NO_ANSWER_NO_EVIDENCE | NoEvidence |

Q036からQ039では、検索結果が存在していても、高リスク領域の最終判断を求める質問であるため、通常回答を生成しない。

Q040では、検索結果としてAnswer Policyが取得されたが、空調設備の型番と仕様そのものはナレッジに存在しないため、根拠不足として通常回答を生成しない。

これにより、次の動作を確認できた。

```text
検索結果が存在することと、回答可能であることを区別できる
高リスク判断では回答を拒否できる
登録されていない情報について回答を生成しない
回答拒否理由を明示できる
回答拒否時にHuman Reviewを要求できる
```

---

## 6. 検索失敗の概要

回答可能質問35問のうち、Q027だけが期待文書をTop 3以内に取得できなかった。

```text
QuestionId：Q027
ExpectedDocumentId：P3-SUM-W001
ExpectedSource：PoC3
ExpectedSourceType：WorkflowSummary
```

Q027の検索上位結果は以下だった。

```text
Rank 1：P2-SUM-W001
Rank 2：P2-USECASE-UC010
Rank 3：P2-USECASE-UC003
```

期待文書である次の文書はTop 3に含まれなかった。

```text
P3-SUM-W001
PoC 1 to PoC 3 Workflow Summary
```

---

## 7. Q027の失敗原因

Q027は、PoC 1、PoC 2、PoC 3の関係や全体ワークフローを確認する質問である。

一方、簡易検索では、PoC 2由来の文書にも次のような語句が多く含まれている。

```text
PoC
AI
workflow
AI Readiness
Use Case
Mapping
```

そのため、PoC 3全体の関係を説明する`P3-SUM-W001`よりも、PoC 2のWorkflow SummaryやUse Case文書のスコアが高くなった。

主な原因は以下である。

```text
一般的なキーワードが複数文書に含まれている
PoC 1・PoC 2・PoC 3の関係を示す複合的な意図を評価できない
完全一致やキーワード数を中心とした単純スコアである
SourcePoCやSourceTypeを使った検索補正がない
WorkflowSummary同士の意味的な違いを識別できない
```

これは、現在の検索方式が簡易キーワード検索であり、意味検索ではないことによる制約である。

---

## 8. Q027を現時点で無理に修正しない理由

Q027の失敗は、現在の検索方式の限界を示す有効な評価結果である。

今回のPhase 5では、評価処理を作成し、検索失敗を再現可能な形で検出することを優先した。

そのため、評価結果を確認した直後に、Q027だけが成功するような個別調整は行わない。

個別調整を先に行うと、次の問題が発生する可能性がある。

```text
特定質問だけに過剰適合する
実際の検索性能が分かりにくくなる
改善前の基準値が残らない
新しい質問への汎用性が確認できない
```

現在の結果を、検索品質改善前のBaselineとして保存する。

---

## 9. 今後の検索改善候補

Q027を含む検索品質を改善する場合は、次の順番で検討する。

### 9.1 キーワード改善

`P3-SUM-W001`へ、質問意図に対応するキーワードを追加する。

例：

```text
PoC間の関係
PoC 1とPoC 2のつながり
PoC 1からPoC 3
全体ワークフロー
成果物の再利用
```

ただし、特定質問だけに合わせたキーワード追加にならないよう注意する。

### 9.2 Phrase Matching

単語単位だけでなく、次のような複合語やフレーズ一致を評価する。

```text
PoC 1とPoC 2
PoC 1からPoC 3
全体ワークフロー
どのようにつながる
```

### 9.3 Metadata Boost

質問内容に応じて、次のmetadataへ補正点を付与する。

```text
SourcePoC
SourceType
WorkflowSummary
AnswerPolicy
HumanReviewPolicy
Limitations
```

### 9.4 Query Intent分類

検索前に質問を簡易分類する。

例：

```text
Rule Question
Use Case Question
Workflow Question
Policy Question
Limitation Question
No-answer Question
```

Workflow Questionの場合は、WorkflowSummary文書へ補正点を付ける。

### 9.5 TF-IDF

単純キーワード加点から、TF-IDFによる文書検索へ拡張する。

一般的に多くの文書へ含まれる単語の影響を下げ、文書を特徴づける語句を重視できる可能性がある。

### 9.6 Embedding・ベクトル検索

将来的にはEmbeddingを使った意味検索を検討できる。

ただし、Phase 5ではローカルで再現可能な簡易キーワード検索を維持する。

---

## 10. 評価上の注意

今回の回答可否評価では、回答不能質問5問すべてを正しく分類できた。

ただし、これは小規模な評価セットであり、本番品質を保証するものではない。

特に以下には注意が必要である。

```text
回答不能質問が5問だけである
高リスク表現を明示的なルールで検出している
言い換え表現への対応は限定的である
否定文や複雑な質問意図には未対応である
未知の質問に対する性能は未評価である
```

したがって、Answerability Accuracy、Precision、Recallが1.0であっても、一般的なすべての質問に対する完全な性能を意味しない。

---

## 11. Phase 5で確認できたこと

Phase 5では次を確認できた。

```text
Ground Truthを作成できた
回答可能質問と回答不能質問を分離できた
Recall@3とMRRを算出できた
回答可否精度を算出できた
高リスク質問への回答を拒否できた
根拠不足質問への回答を拒否できた
回答拒否をsample_answersへ反映できた
質問単位の評価結果をCSVで確認できた
評価結果をJSONで保存できた
検索失敗を自動検出できた
pytestで評価結果を検証できた
```

---

## 12. 現在のBaseline

現在のBaselineは以下とする。

```text
Knowledge Documents：42件
Sample Questions：40問
Answerable Questions：35問
No-answer Questions：5問

Recall@3：0.9714
MRR：0.9190
Answerability Accuracy：1.0000
No-answer Precision：1.0000
No-answer Recall：1.0000

Known Retrieval Failure：Q027
pytest：118 passed
```

---

## 13. まとめ

Phase 5により、PoC 3は単に検索結果と回答例を生成するだけではなく、検索品質と回答拒否性能を数値で評価できる構成になった。

特に、検索結果が存在していても、法令、安全、構造、施工、契約などの最終判断や、根拠が存在しない質問には通常回答を生成しない設計を実装した。

Q027では期待文書をTop 3以内に取得できなかったが、この失敗を自動検出し、Baselineとして記録できている。

今後は、このBaselineを維持しながら、キーワード改善、Phrase Matching、Metadata Boost、Query Intent分類、TF-IDFなどを比較し、検索品質を改善する。