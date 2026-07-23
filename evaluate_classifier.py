"""
정치성향 분류기 검증 스크립트

docs/complete_test_stratified.csv (라벨 있는 테스트셋 500건)로
models/political_classifier 모델을 실제 추론시켜 accuracy/precision/recall/F1/confusion matrix를 산출한다.
"""
import json
import os

import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix

from modules.classifier import PoliticalClassifier

# label1(1~5, 극진보~극보수) -> 3-class 라벨 매핑 (docs/paper_summary.md 4장 기준)
LABEL1_TO_STANCE = {
    1: "progressive",
    2: "progressive",
    3: "neutral",
    4: "conservative",
    5: "conservative",
}

TEST_CSV = "docs/complete_test_stratified.csv"
EVAL_INPUT_JSONL = "data/3_classified/eval_input.jsonl"
EVAL_OUTPUT_JSONL = "data/3_classified/eval_output.jsonl"


def build_eval_jsonl():
    df = pd.read_csv(TEST_CSV)
    df["true_stance"] = df["label1"].map(LABEL1_TO_STANCE)

    os.makedirs(os.path.dirname(EVAL_INPUT_JSONL), exist_ok=True)
    with open(EVAL_INPUT_JSONL, "w", encoding="utf-8") as f:
        for _, row in df.iterrows():
            f.write(json.dumps({
                "title": row["title"],
                "content": row["content"],
                "true_stance": row["true_stance"],
            }, ensure_ascii=False) + "\n")
    return len(df)


def main():
    n = build_eval_jsonl()
    print(f"평가 대상: {n}개 (from {TEST_CSV})")

    classifier = PoliticalClassifier(model_dir="models/political_classifier", device="cpu")
    classifier.classify_jsonl(EVAL_INPUT_JSONL, EVAL_OUTPUT_JSONL, batch_size=32)

    y_true, y_pred = [], []
    with open(EVAL_OUTPUT_JSONL, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            y_true.append(row["true_stance"])
            y_pred.append(row["political_stance"])

    labels = ["progressive", "neutral", "conservative"]
    print("\n" + "=" * 70)
    print("classification_report")
    print("=" * 70)
    print(classification_report(y_true, y_pred, labels=labels, target_names=labels, digits=4))

    print("=" * 70)
    print("confusion_matrix (행=실제, 열=예측) — 순서: progressive, neutral, conservative")
    print("=" * 70)
    print(confusion_matrix(y_true, y_pred, labels=labels))


if __name__ == "__main__":
    main()
