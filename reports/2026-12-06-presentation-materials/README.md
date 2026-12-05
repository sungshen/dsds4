# DSDS 4팀 발표 근거 자료 — 2026-12-06

**GitHub에서는 이 README와 아래 Markdown·PPTX·PDF를 확인하세요.** HTML 화면을 보려면 [전체 자료 ZIP](../DSDS4_발표근거자료_20261206.zip)을 내려받아 압축을 풀고 [index.html](index.html)을 브라우저로 여세요. 별도 서버·API 키·대규모 다운로드가 필요하지 않습니다.

| 자료 | 내용 |
| --- | --- |
| [발표 근거자료](발표_근거자료.md) · [HTML](발표_근거자료.html) | 실제 역할·시계열·12개 시행착오·제품별 구분·최신 결과·출처 |
| [14장 구성안](발표_구성안.md) · [HTML](발표_구성안.html) | 약 12분 구성, 발언 초안, 그림 선택, 질의응답 |
| [기존 결과 PPTX](presentation/DSDS_위성결합_1팀설정일치_2024_2025.pptx) · [PDF](presentation/DSDS_위성결합_1팀설정일치_2024_2025.pdf) | 검수 완료한 21장 모델 결과 파일을 변경 없이 재사용 |
| [메시지](팀원_공유_메시지.txt) | 팀원 공유용 초안, 실제 전송하지 않음 |
| [역할](history/contributions.csv) · [연표](history/timeline.csv) | 당사자 설명·카톡·노션·코드 이력의 연결 |
| [브랜치](history/branch_heads.json) · [커밋](history/commits.csv) · [변경 파일](history/branch_changed_files.csv) | master·NGII·L2G 별도 범위와 병합 여부 |
| [비교 지표](metrics/paired_comparison.csv) · [40조건 지표](metrics/all_test_metrics.csv) | AP·F1·재현율·고친/새 오답·TP/FP/FN/TN |
| [출처](source_index.html) · [CSV](source_index.csv) | 29개 출처와 확인 범위 |
| [기록 대조 메모](evidence/기록_대조_메모.md) | 관련 카톡·대화의 필요한 사실만 요약 |
| [파일 체크섬](file_manifest.csv) · [검증](verification.json) | 사본 일치·수치·파일 연결 검사 |

완료 실험의 설명은 [원문 사본](evidence/model_experiment_README.md)에 있습니다. 전체 학습 모델·예측·오답 원본은 로컬의 `modeling/team1_viirs_matched_20261205/`에 보존합니다. 공유 ZIP은 발표 문서·지표·검증 기록을 포함하며, 문서 링크를 열기 위해 그 실험 폴더가 필요하지 않습니다.

과거 노션 기록은 시행착오로 보존합니다. 이번 공유 묶음은 발표 자료와 기존 결과의 요약·검증 기록입니다. 원래 완료 산출물과 사이드프로젝트는 기존 위치에 보존했습니다. 브랜치·커밋 표는 이 발표 자료를 게시하기 전의 이력 기준점입니다.

`evidence/l2g/`와 `evidence/ngii/`는 해당 커밋의 문서 원문 사본입니다. 그 문서 안의 옛 상대 경로는 원래 저장소 구조를 기준으로 하므로, 원문 링크와 관련 코드는 `source_index.csv`의 고정 커밋 GitHub 경로에서 확인하세요. 자료집의 링크 검사는 새로 작성한 최상위 Markdown·HTML과 배포 파일을 대상으로 합니다.

이 폴더의 `.gitattributes`는 Git 줄바꿈 변환을 끄고 PDF·PPTX·PNG를 바이너리로 관리합니다. 따라서 GitHub에서 받은 파일과 ZIP 안의 파일을 같은 바이트 체크섬으로 확인할 수 있습니다.

이 폴더의 `build_materials.py`는 기존 자료의 사본·이력·요약을 구성합니다. 재생성에는 작성자 환경의 완료 실험 폴더가 필요하지만, 배포 파일 열기에는 필요하지 않습니다. 영상 수집·crop·모델 재학습·원격 게시를 실행하지 않습니다.
