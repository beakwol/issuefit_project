# 정치 성향 분류 모델 (KoBigBird + TextCNN Attention V7)

파이프라인 Step 3에서 사용하는 **진보/보수/중립** 분류 모델입니다.

## 모델 다운로드

아래 링크에서 학습된 모델 폴더 전체를 다운로드한 뒤, 이 디렉터리(`models/political_classifier/`)에 압축 해제하여 덮어쓰세요.

- **Google Drive (모델 폴더):**  
  https://drive.google.com/drive/folders/1JuBNtzjHae9RNY0K_MYHNoJ-0zNN-PcE?usp=drive_link  
  - 폴더명: `kobigbird_textcnn_attention_v7_20260103_161000`
  - 포함 파일: `config.json`, `model.safetensors`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `vocab.txt`, `training_args.bin` 등

## 필요한 파일

- `config.json` — 모델/학습 설정
- `model.safetensors` — 학습된 가중치 (또는 `pytorch_model.bin`, `model.pt`, `model.pkl` 중 하나)
- `label_mapping.json` — 클래스 라벨 매핑 (없으면 자동 생성)
- `tokenizer/` — 토크나이저 파일들 (또는 루트에 `tokenizer.json`, `vocab.txt` 등)

## 참고

- BERT: `monologg/kobigbird-bert-base`
- 클래스: 진보(0), 중립(1), 보수(2)
- V7 노트북(`V7_final_fixed6.ipynb`)에서 학습한 모델과 동일합니다.
