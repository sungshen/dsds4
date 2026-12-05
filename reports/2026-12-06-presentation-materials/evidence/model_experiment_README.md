# 1팀 학습 설정을 맞춘 연도별 VIIRS 비교

현재 기준 실험입니다. `../team1_viirs_20261205/`는 설정 변경 예비 실험으로 보존합니다.

## 확정 조건

2024년과 2025년을 각각 분리합니다. split은 해당 연도 1~6월 학습·7~12월 평가입니다. pooled는 직전 6개월로 학습하고 다음 1개월을 평가하며 7~12월을 합쳐 채점합니다. 이 연도별 분할은 사용자가 확정한 변경입니다.

그 외 학습 하이퍼파라미터는 1팀이 전달한 10개 `model_config.yaml`의 공통 값을 사용합니다. 이전 7일, horizon 1, seed 42, 임계값 0.5, 입력 변수와 순서, 인코더 구조·정규화·가중치·분류기 구조를 유지합니다.

- 기상 인코더: 5 epochs, batch 1024, 학습 raw-day 최대 200,000행.
- 위성 인코더: **200 epochs, batch 64, 학습 구간의 관측 행 전체**. 200,000행으로 제한하지 않습니다.
- CNN: **10 epochs, batch 256**. `protocol_original/src/cnn.py`의 `fit`을 직접 호출해 원래 Torch DataLoader 셔플·정규화·Adam·양성 가중치를 유지합니다.
- Logistic·Forest·XGBoost·Dummy: `protocol_original/src/models.py`의 `tab_fit`을 직접 호출합니다. Logistic 반복 상한 300도 원래대로 두고 수렴 경고를 기록합니다.
- 실행 장치: CPU. 각 연도 작업에 CPU 2개를 할당합니다. `n_jobs=-1`은 할당한 CPU를 사용합니다.

1팀 원래 결과는 환경이 두 종류였습니다. Logistic은 Python 3.12.16·NumPy 2.3.5·pandas 2.2.3·sklearn 1.8.0이고, 다른 모델은 Python 3.14.4·NumPy 2.5.5·pandas 3.1.2·sklearn 1.9.1입니다. 새 수치 단독/위성 결합 비교는 Logistic CPU 계열 환경으로 통일합니다. PyTorch는 같은 2.15.0 릴리스이며 OS별 빌드 표기가 다릅니다. **학습 하이퍼파라미터 일치와 원래 모든 실행 환경의 비트 단위 재현을 구분합니다.** 상세 대조는 `validation/training_settings_match.json`에 있습니다.

대조 기준은 전달받은 설정 파일, 원본 프로토콜 코드와 저장된 예측입니다. 과거 1팀의 학습 가중치 파일은 제공되지 않았으며, 평가 분할도 요청에 따라 다르므로 과거 모델 가중치와 동일하다고 주장하지 않습니다. 새로 저장한 각 모델의 실제 설정은 별도 검사합니다. 분류 정답은 재난번호·행정동별 첫 피해 기록일입니다. 이후 피해 기록일은 `damage_flag=1`이어도 분류 정답은 0이므로, 오답 표에서 첫 기록일·이후 기록일·기록 없음 상태를 구분합니다.

## 원천·용량

`protocol_original/`, `provided_results/`와 위성 입력은 예비 실험에서 검증한 파일을 처음에 연결해 사용했습니다. 학습 완료 후 원본 코드·1팀 결과·수치 CSV·위성 집계를 이 폴더 안에 보존했고, 파일 내용이 같은지 SHA-256으로 확인했습니다. 큰 파일은 APFS 복제로 공간을 공유하면서도 파일 내용이 서로 독립되게 보존했습니다. 상세 기록은 `validation/input_preservation.json`입니다. 결합 표 약 71MiB는 1팀과 같은 pandas 2.2.3의 원본 CSV 읽기 함수로 만들었습니다. CSV parser의 소수점 끝자리 차이가 float32 입력 일부에도 남는 것을 발견해 학습 전에 바로잡았으며, 2,601,629행의 기상 값·키·정답을 전수 대조했습니다. 위성 입력이 같은지 해시로 확인한 사전학습 상태만 재개했습니다. 상세 기록은 `validation/csv_alignment.json`, `validation/matched_numeric_source_check.json`입니다. R2 원본 영상을 전수 다운로드하지 않았습니다.

ARD는 사용자가 지정한 `ngii-ard-2025` 브랜치(5fa540e5aa20b796d2bef314ea37c6a910ae1b15)의 2,078개 전체 트리도 확인했습니다. 국토위성 메타데이터·목록은 있으며 원본 ZIP은 Git 제외 폴더에 보관했다고 기록합니다. 이어 사용자가 공유한 [DSDS4_폭우_ARD](https://drive.google.com/drive/folders/11HfONjPlDtiLH7X4E3Igjh17AfoHwQsy)에서 실제 Sentinel-1 RTC·Sentinel-2 L2A 원본을 확인했습니다. 이 센서들을 국토위성 CAS500와 구분합니다.

- 7개 사건, 17개 제품에서 필요한 TIF 50개와 STAC 17개만 받았습니다. 약 0.54GB이며 TIF 50개 모두 제공 체크섬과 일치했습니다.
- 실제 픽셀을 블록 단위로 읽어 촬영시각·CRS·band·격자·nodata를 확인하고, 원래 격자의 영역 밖·미관측·구름·그림자·수역 분류 마스크 17개를 보존했습니다. 원본 RGB·VV와 품질 분류를 `ard/derived/report.html`에서 확인할 수 있습니다.
- 제공된 Sentinel 관측은 모두 7~9월 사건 중·후입니다. 1~6월 학습 영상이 없으므로 현재 확정한 이전 7일 입력에 넣지 않았습니다. ARD는 사후 공간 사례 확인에 포함하며, VIIRS 결합 성능과 구분합니다. 사례 ID E1~E7과 수치 자료의 공식 재난번호도 임의로 같게 취급하지 않았습니다.
- SCL의 수역에는 상시 하천·바다가 포함됩니다. SAR의 어두운 픽셀이나 SCL 수역을 공식 피해 정답으로 만들지 않았습니다. 광학 STAC의 보정 적용 표시와 band offset이 충돌해 MNDWI 계산은 보류했습니다. 원본·보정 값·관련 출처를 남겼습니다.
- 발표용 원본 픽셀 확대 그림은 `presentation_case_views.py`로 만들었습니다. E4는 빈 배경을 줄이기 위해 가장 넓게 연결된 관측 영역을 표시하며, 피해나 모델 결과를 보고 범위를 고르지 않았습니다. 전체 범위는 기존 보고서에 보존합니다. 표시 범위·원본 SHA·최근린 표시 축소 규칙은 `ard/derived/presentation/view_provenance.json`에 있습니다. 이 그림에서 품질 통계를 다시 계산하지 않았습니다.

추가 공유된 [panel_daily_v2](https://drive.google.com/drive/folders/1W7vMDdLUTl1MgVia9-EEVkeqmqnMosHS)는 월별 수치 패널입니다. 24개 파일 약 28MB를 제공 SHA-256으로 검증하고 원래 모델 입력의 2,601,629행과 대조했습니다. 날짜·행정동·두 정답 열은 모두 같고 기상 값에는 최대 2.28e-13의 CSV/Parquet 끝자리 차이만 있습니다. 비트 단위 일치와 수치 허용오차 내 일치를 구분해 기록했습니다. 모델은 1팀 CSV 읽기 방식을 유지하며, 추가 피해액·정답 열이나 새 기상 변수를 입력에 넣지 않았습니다. `panel_v2/source/comparison.json`, `comparison_by_month.csv`에서 확인할 수 있습니다.

## 실행과 재개

```sh
zsh modeling/team1_viirs_matched_20261205/python.sh modeling/team1_viirs_matched_20261205/run_models.py --years 2024
zsh modeling/team1_viirs_matched_20261205/python.sh modeling/team1_viirs_matched_20261205/run_models.py --years 2025
```

각 연도 로그는 `logs/training_2024.log`, `logs/training_2025.log`입니다. 위성 인코더는 매 epoch마다 모델·Adam·Torch RNG·NumPy RNG 상태를 저장하므로 중단 후 정확히 이어갑니다. 원본 함수와 중단·재개 결과가 작은 고정 데이터에서 비트 단위로 같은지 회귀 검사했습니다. 완료 모델은 입력·설정·코드 해시가 같을 때만 재사용합니다.

현재 실행은 `run_parallel.py --workers 3`으로 독립 평가 구간을 최대 세 작업에서 처리합니다. 학습 함수·배치·epoch는 바꾸지 않습니다. 평가 구간별 잠금을 사용하고, 완료된 결과를 재학습하지 않습니다. 로그는 `logs/training_parallel.log`와 `logs/training_<year>_<strategy>_fold_<nn>.log`입니다. 재개할 때는 기존 순차 또는 병렬 실행이 끝났는지 먼저 확인하고 한 실행기만 사용합니다.

CPU 8개와 메모리 45% 여유를 확인한 뒤 마지막 2025년 12월 평가 한 구간을 `run_auxiliary_fold.py`로 추가 병행했습니다. 원래 실행기의 변경하지 않은 worker와 동일한 평가 구간 잠금을 사용하며, 최대 동시 작업은 4개·할당 CPU 스레드는 8개입니다. 본 실행기가 해당 구간에 도달하면 완료된 동일 결과를 검사해 재사용합니다. 학습 조건·난수·분할은 바꾸지 않았습니다. 실제 추가 실행 기록은 `validation/auxiliary_execution_plan.json`과 `auxiliary_execution_completion.json`입니다.

```sh
zsh modeling/team1_viirs_matched_20261205/python.sh modeling/team1_viirs_matched_20261205/run_parallel.py --workers 3
```

모든 학습 후 `analyze.py`가 40개 조건의 평가 키·정답·예측·오류 계산을 전수 검증합니다. 그 뒤 `make_report.py`로 결과와 오답 표를 만들고 발표 자료를 완성합니다. 예비 실험 점수를 기준 실험의 결론으로 사용하지 않습니다.

## 결과 파일 확인

2026-12-06 기준 40개 조건·20개 쌍 비교와 140개 평가 구간·모델 출력이 완료됐습니다. 실제로 학습한 모델은 120개이며 동일한 첫 월은 재사용했습니다. 저장된 예측 26,194,240행을 전수 대조한 수치이며, 같은 평가 행이 조건마다 반복되므로 독립 관측 2,619만 건이라는 뜻은 아닙니다. 최종 완료 기록은 `completion.json`의 `status=COMPLETE`입니다.

Dummy를 제외한 16개 비교에서 AP는 9개 개선·7개 악화, 전체 오답 수는 14개 감소·2개 증가했습니다. 오답 감소와 피해 미탐 감소는 다르므로 FP·FN과 재현율을 함께 확인합니다. 1팀의 원래 Logistic 반복 상한 300을 유지한 24개 학습은 모두 상한 안에 수렴하지 않았으며 해당 결과를 별도로 기록했습니다.

| 파일 | 내용 |
| --- | --- |
| `outputs/analysis/report.html` | 전체 비교와 오답 검색. 미리보기는 앞 200행이며 전체 파일 다운로드를 함께 제공합니다. |
| `outputs/analysis/paired_comparison.csv` | 20개 수치 단독/위성 결합 비교, AP·F1·재현율·고친 오답·새 오답. |
| `outputs/analysis/errors/` | 모델별 수치 단독 오답 전체, 두 모델의 전체 오답 비교, 기상·위성 관측 수치를 포함한 Parquet와 CSV.gz. |
| `outputs/<year>/<strategy>/fold_<nn>/` | 실제 분할, 인코더, 모델, 예측, 학습 설정과 체크섬. 동일한 첫 월의 pooled는 split 모델을 재사용합니다. |
| `provided_results/` | 1팀이 전달한 기존 10개 실행 결과. 새 분할 결과와 별도로 보존합니다. |
| `ard/derived/report.html` | 7개 사건의 실제 Sentinel 영상, 품질 분류 및 관측 한계. |
| `panel_v2/source/` | 추가 공유 수치 자료의 원본 정의서·품질 기록·24개월 전수 대조 결과. |
| `presentation/output/` | 21장 편집 가능한 PowerPoint, 동반 PDF, 발표 대본. |
| `validation/` | 원본 학습 설정·실제 저장 모델·평가 정답·PPTX 수치·화면 검수 기록. |

학습 완료 후 원본 코드·수치 CSV·1팀 결과·검증된 위성 집계를 이 폴더 안에 보존합니다. 최종 `DELIVERABLE_CHECKSUMS.csv`에는 입력, 출력, 원본 프로토콜과 재현 코드를 함께 기록합니다. 이 Mac의 실제 패키지 버전은 `requirements-lock.txt`, `validation/imported_runtime_check.json`에 있으며 ARD 원본 검수 환경은 `ard/derived/audit.json`에 별도로 남깁니다.

동반 PDF는 최종 PowerPoint 파일을 다시 불러온 고해상도 렌더링으로 만들어 한글과 그래프 표시를 보존합니다. 편집은 PowerPoint에서 합니다. 최종 파일을 다시 불러온 렌더링과 PDF 21페이지를 확인했고, 편집 가능한 그래프 4개의 내부 값·연결된 엑셀 표·F1 표를 결과 CSV와 대조했습니다. `audit_pdf.py`는 PDF에 포함된 모든 이미지가 최종 PowerPoint 렌더링과 픽셀 단위로 같은지도 확인합니다. 실제 PowerPoint 앱에서 열어 검수한 것은 아니며 사용한 도구와 검수 범위는 `validation/rendered_review.json`에 기록합니다.
