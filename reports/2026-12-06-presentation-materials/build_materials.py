"""Assemble a small, source-indexed presentation pack from existing results.

This script reads local Git objects and completed experiment artifacts. It does
not collect observations, train models, alter Git refs, or publish anything.
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT / "modeling/team1_viirs_matched_20261205"
MASTER = "ad50d5784cf7adb3cc9546205e52377b090c5ccf"
NGII = "5fa540e5aa20b796d2bef314ea37c6a910ae1b15"
L2G = "cdb61f5d05a0f2cd507be2ffc6d930f6f0b4c06b"
EXPECTED_PPTX = "35fff68ce71227a0b567508f19ea8ed2542d63097ae269285d9703ca1a7f870f"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", "-c", "core.quotepath=false", *args], cwd=ROOT, text=True).strip()


def save_json(p: Path, value) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def save_csv(p: Path, rows: list[dict], fields=None) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def copy(src: Path, rel: str) -> None:
    out = HERE / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, out)
    assert sha(src) == sha(out)


def copy_git(ref: str, source: str, rel: str) -> None:
    out = HERE / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(subprocess.check_output(["git", "show", f"{ref}:{source}"], cwd=ROOT))


def gh(ref: str, path: str) -> str:
    return f"https://github.com/sungshen/dsds4/blob/{ref}/{quote(path)}"


def assemble_evidence() -> list[dict]:
    folders = ["history", "evidence/l2g", "evidence/ngii", "metrics", "figures", "presentation"]
    for name in folders:
        (HERE / name).mkdir(exist_ok=True, parents=True)
    heads = []
    for name, expected in [("master", MASTER), ("ngii-ard-2025", NGII), ("viirs-l2g-silver-2024h2", L2G)]:
        git("cat-file", "-e", expected + "^{commit}")
        ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", expected, MASTER], cwd=ROOT).returncode == 0
        heads.append({"branch": name, "sha": expected, "included_in_master": ancestor})
    save_json(HERE / "history/branch_heads.json", {
        "observed_date_kst": "2026-12-06", "repository": "sungshen/dsds4",
        "remote_verification": "Historical snapshot before this material publication: GitHub branches API read on 2026-12-06; all three heads matched local origin refs at capture",
        "source": "https://api.github.com/repos/sungshen/dsds4/branches?per_page=100", "branches": heads,
    })
    commits = []
    for line in git("log", MASTER, NGII, L2G, "--reverse", "--format=%H%x1f%aI%x1f%an%x1f%s").splitlines():
        commit, date, author, subject = line.split("\x1f", 3)
        commits.append({"sha": commit, "author_date": date, "commit_author": author,
                        "subject": subject, "source": f"https://github.com/sungshen/dsds4/commit/{commit}",
                        "attribution_note": "Commit authorship is not exclusive real-world task ownership"})
    save_csv(HERE / "history/commits.csv", commits)
    changes = []
    for branch, ref in [("ngii-ard-2025", NGII), ("viirs-l2g-silver-2024h2", L2G)]:
        for line in git("diff", "--name-status", "88395b0f", ref).splitlines():
            state, path = line.split("\t", 1)
            changes.append({"branch": branch, "base": "88395b0f", "head": ref,
                            "status": state, "path": path, "source": gh(ref, path)})
    save_csv(HERE / "history/branch_changed_files.csv", changes)
    contributions = [
        {"name": "성신", "role": "NASA 전체 수집·R2 운영·재구축·검증·플랫폼·모델 결합, GK2A 조사·처리",
         "evidence": "S06;S07;S08;S09;S12;S13;S16;S19;S20", "scope": "AI 도구를 활용한 코드·실행 포함; Git 계정 Shin Seong"},
        {"name": "정유경", "role": "NASA L2G 테스트·QA, 이윤선과 ARD 공동 수집, 메타데이터와 공유 자료 정리",
         "evidence": "S02;S03;S06;S07;S08;S10;S11", "scope": "초기 L2G 제품과 현재 I05 모델 입력을 구분"},
        {"name": "최윤정", "role": "폭우 사건·피해 지역·출처 수집, 영상 미확보 시각 확인, Sentinel 보완 시도",
         "evidence": "S04;S06;S07;S08", "scope": "당시 다운로드 진행 수량은 검증된 완료 수량으로 세지 않음"},
        {"name": "이윤선", "role": "정유경과 ARD 공동 수집, 사건 지역·2025년 자료 정리 참여",
         "evidence": "S02;S04;S06;S08", "scope": "사용자 직접 확인과 카톡의 공동 작업 기록 우선"},
    ]
    save_csv(HERE / "history/contributions.csv", contributions)
    timeline = [
        ("2026-11-12~16", "성신", "GK2A 원천·기간 확장 및 Bronze/Silver 처리", "S09;S12;S13", "커밋 기록"),
        ("2026-11월 중순", "정유경", "NASA L2G 3종 검색·7월 81관측 Bronze/Silver 시범", "S03;S06", "당시 진행 기록"),
        ("2026-11-16", "팀", "전국 NASA 수집·사건별 ARD 사례·메타데이터 역할 조율", "S06", "카톡"),
        ("2026-11-19", "정유경", "L2G 2024H2 536관측·QA v2·면적 가중치 인계 기록", "S10", "브랜치 문서"),
        ("2026-11-20", "성신", "NASA 전체 기간 다운로드·서버 처리·R2 저장 진행 공유", "S06;S09", "카톡·커밋"),
        ("2026-11-20", "최윤정", "폭우 사건·피해 지역·출처 노션 정리 진행 공유", "S04;S06", "카톡·노션"),
        ("2026-11-20~21", "정유경·이윤선", "ARD 공동 수집·지역 분담·2025년 대상 정리", "S06;S08;S11", "공동 작업"),
        ("2026-11-21~22", "정유경·이윤선", "NGII 2024/2025 수집 대장·XML 브랜치 및 PR", "S09;S11", "원본은 Git 제외"),
        ("2026-11-22", "성신", "SSH 인증 접근 복구와 R2 기본 존재·메타데이터 검사", "S16", "사용자 첨부 기술 보고서"),
        ("2026-11-22~23", "성신", "287픽셀 원본 검증·하루 한 장면 정책 수정·전체 관측 재구축", "S01;S13;S16", "역사적 진행 기록과 후속 검증 연결"),
        ("2026-11-23", "성신", "R2 Gold 플랫폼·검증 후 게시·시각/장면 분리·회귀 검사", "S09;S13;S17", "당시 검수 범위 명시"),
        ("2026-11-23", "최윤정", "미확보 시각 Sentinel-2 보완 수집 진행 보고", "S06", "완료 수량으로 확정하지 않음"),
        ("2026-11-23", "팀", "ARD 전수 범위와 대표 사건별 사례의 요구 범위 재확인", "S06;S07", "요구 해석 조율"),
        ("2026-11-25~26", "성신", "I05 처리 완료·711일/20일 구분·백업·Hetzner 종료", "S12;S14", "최신 운영 완료 기록"),
        ("2026-11-26", "성신", "수집·정제·변수·한계·공유 인계와 전체 Gold 내용 검사", "S09;S14;S15", "재수집·재처리 없이 기존 자료 정리"),
        ("2026-11-30", "팀", "수치 오답 대조·영상 결합 효과·5개 모델 비교 방향 공유", "S07", "실습 지침 전달"),
        ("2026-12-03", "정유경", "1팀 수치 모델 결과 ZIP 전달", "S07;S18", "원본 CSV와 구분"),
        ("2026-12-04", "정유경·성신", "수치 원본 CSV 전달·누락 해소", "S07;S18;S19", "카톡·원본 검증"),
        ("2026-12-05", "정유경", "실제 ARD Drive 공유 경로 전달", "S07;S24", "실제 센서 Sentinel로 확인"),
        ("2026-12-05~06", "성신", "1팀 설정 일치·CSV 입력 전수 대조·연도별 40조건 비교", "S19;S20;S22;S29", "기존 결과·예비 실험 보존"),
        ("2026-12-05~06", "성신", "R2 711 Gold 재대조·7사건/50TIF·추가 24개월 패널 검수", "S23;S24;S25", "필요 자료만 다운로드"),
        ("2026-12-06", "성신", "모델 완료 검증·오답 분석·결과 PPTX/PDF·발표 이력 정리", "S20;S21;S26", "완료 결과 중 발표·요약·검증 자료 공유"),
    ]
    save_csv(HERE / "history/timeline.csv", [dict(zip(["date", "contributor", "work", "sources", "status_scope"], row)) for row in timeline])
    for p in ["docs/viirs_bronze.md", "docs/viirs_silver.md", "docs/HANDOFF_viirs_local.md"]:
        copy_git(L2G, p, "evidence/l2g/" + Path(p).name)
    copy_git(L2G, "docs/figures/silver_check_2024H2_monthly.png", "figures/l2g_monthly_quality.png")
    copy_git(L2G, "docs/figures/silver_check_VJ109GA_20240704.png", "figures/l2g_position_check.png")
    for p in ["docs/폭우지역_행정동_전수목록_진행현황.md", "docs/tickets/NGII-01_2025_국토위성_원본_다운로드.md", "docs/tickets/NGII-02_2024_국토위성_원본_다운로드.md"]:
        copy_git(NGII, p, "evidence/ngii/" + Path(p).name)
    for src, dst in [
        (ROOT / "docs/VERIFICATION.md", "evidence/master_verification.md"),
        (ROOT / "reports/2026-11-26-data-handoff/summary.json", "evidence/handoff_summary.json"),
        (ROOT / "reports/2026-11-26-data-handoff/gold/gold_validation_summary.json", "evidence/gold_validation_summary.json"),
        (RUN / "completion.json", "evidence/model_completion.json"),
        (RUN / "validation/training_settings_match.json", "evidence/training_settings_match.json"),
        (RUN / "validation/final_model_audit.json", "evidence/final_model_audit.json"),
        (RUN / "validation/data_quality_audit.json", "evidence/data_quality_audit.json"),
        (RUN / "validation/r2_snapshot_check.json", "evidence/r2_snapshot_check.json"),
        (RUN / "ard/derived/audit.json", "evidence/ard_audit.json"),
        (RUN / "ard/derived/presentation/view_provenance.json", "evidence/ard_view_provenance.json"),
        (RUN / "panel_v2/source/comparison.json", "evidence/numeric_panel_comparison.json"),
        (RUN / "validation/matched_numeric_source_check.json", "evidence/matched_numeric_source_check.json"),
        (RUN / "README.md", "evidence/model_experiment_README.md"),
        (ROOT / "tables/ngii/event_summary.csv", "metrics/ngii_event_inventory.csv"),
        (RUN / "outputs/analysis/paired_comparison.csv", "metrics/paired_comparison.csv"),
    ]:
        copy(src, dst)
    all_metrics = read_csv(RUN / "outputs/analysis/metrics.csv")
    save_csv(HERE / "metrics/all_test_metrics.csv", [r for r in all_metrics if r["population"] == "all_test_rows"])
    for p in (RUN / "outputs/analysis/figures").glob("*.png"):
        copy(p, "figures/" + p.name)
    for p in (RUN / "ard/derived/presentation").glob("*.png"):
        copy(p, "figures/" + p.name)
    pptx = RUN / "presentation/output/DSDS_위성결합_1팀설정일치_2024_2025.pptx"
    assert sha(pptx) == EXPECTED_PPTX, "Existing deck changed; review before reusing"
    for p in (RUN / "presentation/output").iterdir():
        if p.is_file() and not p.name.startswith("~$") and p.suffix in {".pptx", ".pdf", ".txt"}:
            copy(p, "presentation/" + p.name)
    return commits


def sources() -> None:
    entries = [
        ("S01", "노션", "4조 가이드라인과 시행착오 일지", "https://app.notion.com/p/4-63648d14af5e820689e1818ca5525e0b", "공개 UI 읽기; 당시 상태를 최신 완료로 소급하지 않음"),
        ("S02", "노션", "데이터 확인 및 역할 분담", "https://app.notion.com/p/2-d0648d14af5e838bbc3881ac931f51c5", "초기 역할과 대안 원천 토의; 현재 역할은 사용자 직접 설명 우선"),
        ("S03", "노션", "NASA VIIRS 초기 진행상황", "https://app.notion.com/p/NASA_VIIRS_-_-57248d14af5e82cd9667019f7c1afb68", "7월 81관측 시험; 이후 하반기 브랜치와 시점 구분"),
        ("S04", "노션", "폭우 사건 확인", "https://app.notion.com/p/3-1-ea148d14af5e822bad2c01bbdc800a18", "7개 대표 사건; 2024년18행·2025년33행 사건지역 출처 표. 원문 뉴스 전체를 재검증한 것은 아님"),
        ("S05", "노션", "폭우 사건 ARD 원본", "https://app.notion.com/p/3-2-ARD-1f548d14af5e8396a84e810793132e92", "초기 검색·다운로드 후보 상태; 이후 실제 대장과 구분"),
        ("S06", "사용자 제공 카톡", "KakaoTalk_Snapshot_20261206_015657.png", "evidence/기록_대조_메모.md", "초기 시험·공동 수집·지역 분담·Sentinel 시도; 원문 이미지 배포 제외"),
        ("S07", "사용자 제공 카톡", "KakaoTalk_Snapshot_20261206_015658_1.png", "evidence/기록_대조_메모.md", "관측 범위 수정·1팀 결과와 원본 구분·Drive 전달; 원문 이미지 배포 제외"),
        ("S08", "현재 대화", "사용자가 직접 확인한 실제 역할", "history/contributions.csv", "NASA 테스트 정유경/전체 수집 성신/사건 최윤정/ARD 정유경·이윤선"),
        ("S09", "Git", "원격 브랜치·커밋과 변경 파일", "history/branch_heads.json", "GitHub API 3개 head 확인; 로컬 Git 객체로 병합 여부·변경 이력 대조"),
        ("S10", "Git 브랜치", "L2G 시험 인계·Bronze·Silver", gh(L2G, "docs/HANDOFF_viirs_local.md"), "기존 원본/파생 이미지 전수 재다운로드 없이 코드·표·검사 기록 확인; evidence/l2g 사본"),
        ("S11", "Git 브랜치", "NGII 검색·다운로드·XML 이력", gh(NGII, "docs/폭우지역_행정동_전수목록_진행현황.md"), "대장·원천 메타데이터의 이력이며 원본 현 접근·픽셀 QC와 구분; evidence/ngii 사본"),
        ("S12", "Git master", "11/26 기준 저장소 데이터 구성", gh(MASTER, "README.md"), "발표 자료 게시 전 master의 인계 상태를 고정 커밋으로 보존"),
        ("S13", "Git master", "11/23 검수와 오류 수정", gh(MASTER, "docs/VERIFICATION.md"), "회귀 검사·원본 확인·플랫폼 실제 검수의 당시 범위; evidence/master_verification.md"),
        ("S14", "Git master", "11/26 통합 인계 검사", gh(MASTER, "reports/2026-11-26-data-handoff/summary.json"), "기존 자료 검사·목록·단위·제약. 구름 QC·공식 피해 규모 결합 미완료"),
        ("S15", "Git master", "전체 Gold 바이트·실제 내용 검사", gh(MASTER, "reports/2026-11-26-data-handoff/gold/gold_validation_summary.json"), "711파일·7043394행 검사. Bronze/Silver 내용 재스캔·구름 QC 미수행"),
        ("S16", "사용자 첨부 보고서", "SSH 복구·VIIRS 품질 원인과 재구축 기술 보고서", "evidence/기록_대조_메모.md", "당시 기본 검사와 재구축 진행 보고; 키·명령·원문 전체 미포함"),
        ("S17", "연결된 ChatGPT 대화", "서버 콘솔 긴 명령어 입력", "evidence/기록_대조_메모.md", "ID 6b02f02a-05e0-83e8-87ba-dcd066bc4099; 조회 가능한 관련 메시지 검토; 실제 수정 검증 S13"),
        ("S18", "연결된 ChatGPT 대화", "데이터 전달 검증", "evidence/기록_대조_메모.md", "ID 6b12806f-cac4-83ee-9056-969373e6bbcc; 결과·설정과 수치 원본의 구분"),
        ("S19", "완료 실험 설명 사본", "1팀 설정 일치 실험 설명", "evidence/model_experiment_README.md", "완료 실험 설명의 원문 사본. 원본 함수·파라미터·CSV 읽기·기간 분할·실제 센서와 원래 결과 위치"),
        ("S20", "완료 실험 로컬", "완료 기록과 독립 예측 검증", "evidence/model_completion.json", "40조건·20쌍·120학습 모델·140출력·26194240반복 예측 행; final_model_audit.json 동봉"),
        ("S21", "완료 실험 로컬", "예측으로 계산한 비교·전체 평가 지표", "metrics/paired_comparison.csv", "20쌍 및 all_test_metrics.csv의40조건. Dummy 제외 AP9/16·오답14/16 직접 재계산"),
        ("S22", "완료 실험 로컬", "원래 1팀 학습 설정 대조", "evidence/training_settings_match.json", "학습 설정 일치; 원래 모든 환경 비트 단위 일치 아님"),
        ("S23", "완료 실험 로컬", "12/5 실제 R2 Gold 입력 재대조", "evidence/r2_snapshot_check.json", "711 key/size/ETag 전수 비교와 검증된 로컬 바이트 재사용"),
        ("S24", "실제 Drive 영상 및 로컬 검수", "7사건 Sentinel 원본·마스크 확인", "evidence/ard_audit.json", "Drive 11HfONjPlDtiLH7X4E3Igjh17AfoHwQsy;17제품50TIF체크섬·픽셀 검수; 모델 투입 아님"),
        ("S25", "추가 수치 패널", "panel_daily_v2 24개월 대조", "evidence/numeric_panel_comparison.json", "Drive 1W7vMDdLUTl1MgVia9-EEVkeqmqnMosHS;키·정답 일치·미세 반올림 차이; 원래 CSV 모델 유지"),
        ("S26", "기존 발표 결과", "21장 PPTX·PDF·대본", "presentation/DSDS_위성결합_1팀설정일치_2024_2025.pptx", "검수 완료 파일 내용 그대로 재사용; 본 자료집이 전체 팀 통합 최종 슬라이드를 새로 만든 것은 아님"),
        ("S27", "현재 대화의 수업 안내", "사건 전후 실제 피해 규모 추정·추가 대규모 수집보다 정리 우선", "발표_근거자료.md", "제공된 공통 수업 안내의 목표. 현재 분류 비교와 구분"),
        ("S28", "완료 실험 로컬", "정답·입력 누수·자료 품질 검사", "evidence/data_quality_audit.json", "첫 피해 기록일 분류. 피해 금액은 입력 제외; 구름·제공시각 미확인"),
        ("S29", "1팀 제공 결과와 원본 코드", "기존 10개 실행·학습 함수와 수치 입력 대조", "evidence/matched_numeric_source_check.json", "실제 기존 결과·원본 함수는 modeling/team1_viirs_matched_20261205 안에 보존; 가중치 동일 주장 없음"),
    ]
    save_csv(HERE / "source_index.csv", [dict(zip(["source_id", "kind", "title", "location", "checked_scope"], e)) for e in entries])
    private = []
    for n in ["KakaoTalk_Snapshot_20261206_015657.png", "KakaoTalk_Snapshot_20261206_015658_1.png"]:
        p = Path("/Users/seongsin/Downloads") / n
        private.append({"source_file": n, "sha256": sha(p), "bytes": p.stat().st_size,
                        "distribution": "Original private chat screenshot omitted; relevant paraphrase only"})
    save_csv(HERE / "evidence/provided_screenshot_hashes.csv", private)


def diagram() -> None:
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="590" viewBox="0 0 1200 590">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#60758c"/></marker></defs>
<rect width="1200" height="590" fill="#f5f8fc" rx="20"/>
<g font-family="Apple SD Gothic Neo,Malgun Gothic,sans-serif" fill="#132b43">
<text x="40" y="46" font-size="27" font-weight="700">자료별 실제 처리·활용 경로</text>
<text x="40" y="76" font-size="16" fill="#536b82">2026-12-06 · 시험 제품, 현재 모델 입력, 사후 사례를 구분</text>
<g fill="#fff" stroke="#d1deeb" stroke-width="2"><rect x="35" y="106" width="350" height="414" rx="16"/><rect x="425" y="106" width="350" height="414" rx="16"/><rect x="815" y="106" width="350" height="414" rx="16"/></g>
<text x="58" y="143" font-size="22" font-weight="700">NASA 초기 시험</text><text x="58" y="171" font-size="17">정유경 · L2G 지표반사도</text>
<text x="58" y="208" font-size="17">3위성 · 서울 · 2024년 하반기</text><text x="58" y="236" font-size="17">536관측 × 425동</text>
<path d="M210 252V280" stroke="#60758c" stroke-width="2" marker-end="url(#a)"/>
<text x="58" y="311" font-size="17">면적 가중 crop · QA v1→v2</text><text x="58" y="339" font-size="17">standard / strict · 지수 검토</text>
<rect x="56" y="385" width="306" height="98" rx="12" fill="#edf3fb"/>
<text x="72" y="416" font-size="17" font-weight="700">방법·품질 시험의 근거</text><text x="72" y="446" font-size="16">현재 I05 입력·QA와 구분</text>
<text x="448" y="143" font-size="22" font-weight="700">NASA 전체 수집 → 모델</text><text x="448" y="171" font-size="17">성신 · I05 밝기온도</text>
<text x="448" y="208" font-size="17">R2 Bronze → Silver → Gold</text><text x="448" y="236" font-size="17">2024~25 · 711게시일 / 20결측일</text>
<path d="M600 252V280" stroke="#60758c" stroke-width="2" marker-end="url(#a)"/>
<text x="448" y="311" font-size="17">동·날짜 통계 + 1팀 수치 자료</text><text x="448" y="339" font-size="17">동일 학습 설정 · 40조건 비교</text>
<rect x="446" y="385" width="306" height="98" rx="12" fill="#e3f3ef"/>
<text x="462" y="416" font-size="17" font-weight="700">AP·오답·FP/FN 분석</text><text x="462" y="446" font-size="16">시계열 1D CNN · 구름 QC 미완료</text>
<text x="838" y="143" font-size="22" font-weight="700">사건 조사 → 영상 사례</text><text x="838" y="171" font-size="17">최윤정 사건 · 정유경·이윤선 ARD</text>
<text x="838" y="208" font-size="17">7사건 · NGII 목록·XML·제약</text><text x="838" y="236" font-size="17">Drive 원본은 Sentinel 계열</text>
<path d="M990 252V280" stroke="#60758c" stroke-width="2" marker-end="url(#a)"/>
<text x="838" y="311" font-size="17">17제품 · 50TIF 체크섬·픽셀 검수</text><text x="838" y="339" font-size="17">RGB / SAR / 원래 격자 mask</text>
<rect x="836" y="385" width="306" height="98" rx="12" fill="#fff2dc"/>
<text x="852" y="416" font-size="17" font-weight="700">사건 중·후 공간 사례 확인</text><text x="852" y="446" font-size="16">현재 40조건 모델에는 미투입</text>
<text x="40" y="557" font-size="16" fill="#536b82">GK2A 731대표 관측·서울425동 crop은 별도 확보 자료이며 본 모델 입력에는 포함하지 않음.</text>
</g></svg>'''
    (HERE / "figures/data_paths.svg").write_text(svg)


def inline(text: str) -> str:
    tokens = []

    def hold(value: str) -> str:
        tokens.append(value)
        return f"\x00{len(tokens)-1}\x00"

    text = re.sub(r"`([^`]+)`", lambda m: hold("<code>" + html.escape(m[1]) + "</code>"), text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: hold('<a href="' + html.escape(m[2], quote=True) + '">' + html.escape(m[1]) + '</a>'), text)
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: tokens[int(m[1])], text)
    return text


def render_markdown(text: str) -> tuple[str, list[tuple[str, str]]]:
    lines = text.splitlines()
    out, toc = [], []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        h = re.match(r"^(#{1,6}) (.+)$", s)
        if h:
            level, label = len(h[1]), h[2]
            anchor = "h-" + str(i)
            out.append(f'<h{level} id="{anchor}">{inline(label)}</h{level}>')
            if level == 2:
                toc.append((anchor, label))
            i += 1
            continue
        img = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", s)
        if img:
            out.append('<figure><img loading="lazy" src="' + html.escape(img[2], quote=True) + '" alt="' + html.escape(img[1], quote=True) + '"><figcaption>' + html.escape(img[1]) + '</figcaption></figure>')
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"[| :\-]+", lines[i + 1].strip()):
            headers = [c.strip() for c in s.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                assert len(cells) == len(headers), (i, headers, cells)
                rows.append(cells)
                i += 1
            out.append('<div class="table-wrap"><table><thead><tr>' + "".join("<th>" + inline(c) + "</th>" for c in headers) + "</tr></thead><tbody>" + "".join("<tr>" + "".join("<td>" + inline(c) + "</td>" for c in row) + "</tr>" for row in rows) + "</tbody></table></div>")
            continue
        if s.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append("<li>" + inline(lines[i].strip()[2:]) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        paragraph = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||- |!\[)", lines[i].strip()):
            paragraph.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline(" ".join(paragraph)) + "</p>")
    return "\n".join(out), toc


STYLE = '''
:root{--ink:#172f45;--muted:#5c7184;--accent:#0e6d68;--border:#d9e4ed;--bg:#f4f7fb}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);font:16px/1.75 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:var(--ink)}
a{color:#0a656f;text-underline-offset:3px;overflow-wrap:anywhere}header{background:#142f45;color:#fff;padding:32px max(24px,calc((100% - 1160px)/2));}header p{margin:0;font-size:13px;letter-spacing:.06em;color:#c6d5e2}header h1{font-size:30px;margin:8px 0}header a{color:#deeff4;margin-right:22px;font-size:15px}
.layout{max-width:1220px;margin:auto;display:grid;grid-template-columns:224px minmax(0,1fr);gap:28px;padding:34px 24px}aside{position:sticky;top:20px;align-self:start;max-height:90vh;overflow-y:auto;font-size:13px}aside a{display:block;padding:7px 4px;text-decoration:none;color:var(--muted)}main{min-width:0;background:#fff;padding:32px 42px;border:1px solid var(--border);border-radius:16px}h1{font-size:31px;line-height:1.35}h2{font-size:25px;line-height:1.45;margin:48px 0 16px;padding-top:12px;border-top:2px solid #dce9ed;scroll-margin-top:20px}h3{font-size:20px;margin:30px 0 12px}p{margin:15px 0}strong{font-weight:750}code{background:#eef3f8;padding:2px 5px;border-radius:4px;font-size:.88em;overflow-wrap:anywhere}ul{padding-left:22px}li{margin:7px 0}
.table-wrap{overflow-x:auto;max-width:100%;border:1px solid var(--border);border-radius:8px;margin:22px 0}table{border-collapse:collapse;width:100%;min-width:630px;font-size:14px;line-height:1.65}td,th{text-align:left;padding:12px;vertical-align:top;border-bottom:1px solid var(--border);overflow-wrap:anywhere}td:first-child,th:first-child{min-width:72px}th{background:#eaf1f7;font-weight:700}tr:nth-child(even){background:#fafcfe}tr:last-child td{border-bottom:0}figure{margin:24px 0}img{display:block;max-width:100%;height:auto;border-radius:7px;border:1px solid var(--border)}figcaption{font-size:13px;color:var(--muted);margin-top:8px}footer{max-width:1160px;margin:0 auto;padding:0 24px 32px;font-size:13px;color:var(--muted)}.cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:24px 0}.card{background:#eaf4f1;padding:18px;border-radius:12px}.card b{font-size:27px;display:block;line-height:1.2}.card span{font-size:13px;color:var(--muted)}.message{white-space:pre-wrap;background:#f0f5fa;border:1px solid var(--border);padding:22px;border-radius:10px}.pill{display:inline-block;font-size:12px;padding:3px 10px;background:#edede4;color:#565334;border-radius:20px}
@media(max-width:850px){.layout{display:block;padding:18px 12px}aside{position:static;max-height:none;margin-bottom:20px;display:flex;overflow-x:auto;gap:15px;white-space:nowrap}main{padding:24px 20px}header{padding:24px 22px}header h1{font-size:25px}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}h1{font-size:27px}h2{font-size:23px}h3{font-size:19px}}
@media print{header,aside,footer{display:none}.layout{display:block;padding:0}body{background:white;font-size:11pt}main{padding:0;border:0}.table-wrap{overflow:visible}table{min-width:0;font-size:9pt}h2,h3{break-after:avoid}figure,table{break-inside:avoid}a{color:inherit}img{max-height:170mm;width:auto}.cards{grid-template-columns:repeat(4,1fr)}}
'''


def document_html(title: str, body: str, toc=()) -> str:
    menu = "".join(f'<a href="#{a}">{html.escape(t)}</a>' for a, t in toc)
    return '<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(title) + '</title><style>' + STYLE + '</style><header><p>DSDS TEAM 4 · 2026-12-06</p><h1>수집·시행착오·검증·모델 비교</h1><nav><a href="index.html">자료 묶음</a><a href="발표_근거자료.html">작업 이력·근거</a><a href="발표_구성안.html">14장 구성안</a></nav></header><div class="layout"><aside aria-label="목차">' + menu + '</aside><main>' + body + '</main></div><footer>현재 확인된 자료와 원문 이력을 구분한 로컬 발표 자료입니다. 원본 관측 재수집·모델 재학습·GitHub 게시를 실행하지 않았습니다.</footer></html>'


def make_html_and_index() -> None:
    for name in ["발표_근거자료", "발표_구성안"]:
        body, toc = render_markdown((HERE / (name + ".md")).read_text())
        (HERE / (name + ".html")).write_text(document_html(name, body, toc))
    source_rows = read_csv(HERE / "source_index.csv")
    source_table = '<div class="table-wrap"><table><thead><tr><th>ID</th><th>출처</th><th>확인 범위</th></tr></thead><tbody>' + ''.join('<tr><td>' + html.escape(r['source_id']) + '</td><td><a href="' + html.escape(r['location'], quote=True) + '">' + html.escape(r['title']) + '</a></td><td>' + html.escape(r['checked_scope']) + '</td></tr>' for r in source_rows) + '</tbody></table></div>'
    (HERE / "source_index.html").write_text(document_html("출처별 확인 범위", '<h1>출처와 확인 범위</h1>' + source_table))
    msg = html.escape((HERE / "팀원_공유_메시지.txt").read_text())
    cards = '<div class="cards"><div class="card"><b>4명</b><span>역할·공동 기여 확인</span></div><div class="card"><b>40조건</b><span>5모델·2연도·2평가·2입력</span></div><div class="card"><b>9 / 16</b><span>Dummy 제외 AP 개선</span></div><div class="card"><b>7사건</b><span>실제 영상 사례 검수</span></div></div>'
    body = '<span class="pill">발표 공유 자료 · 2026-12-06</span><h1>발표에 바로 쓸 근거를 모았습니다</h1><p>정유경님 NASA 테스트 → 성신님 전체 NASA 수집·운영, 최윤정님 사건 조사, 정유경·이윤선님 ARD 공동 수집으로 이어지는 과정과 시행착오를 정리했습니다.</p>' + cards
    body += '<h2 id="start">먼저 열 자료</h2><ul><li><a href="발표_근거자료.html">작업 이력·기여·12개 시행착오·현재 결과</a> — 노션·카톡·브랜치·검증 파일을 연결했습니다.</li><li><a href="발표_구성안.html">14장 발표 구성안</a> — 약 12분의 화면 구성·발언 초안·질의응답.</li><li><a href="presentation/DSDS_위성결합_1팀설정일치_2024_2025.pptx">기존 21장 결과 PPTX</a> · <a href="presentation/DSDS_위성결합_1팀설정일치_2024_2025.pdf">PDF</a> · <a href="presentation/발표_대본.txt">대본</a> — 완료된 모델 결과를 그대로 재사용했습니다.</li><li><a href="source_index.html">29개 출처와 확인 범위</a> · <a href="history/contributions.csv">역할 표</a> · <a href="history/timeline.csv">작업 연표</a> · <a href="history/commits.csv">커밋 이력</a>.</li></ul>'
    body += '<h2 id="result">최신 결과의 읽는 법</h2><p>위성 결합 후 AP는 16쌍 중 9개 개선됐고 전체 오답은 14개 줄었습니다. 2024 XGBoost처럼 전체 오답이 줄어도 피해 미탐이 늘 수 있어 FP/FN을 함께 봅니다. 이번 모델은 I05 통계와 시계열 1D CNN을 포함한 비교입니다. ARD는 모델 입력이 아닌 사후 공간 사례로 검수했습니다.</p><p><a href="metrics/paired_comparison.csv">20쌍 비교 CSV</a> · <a href="metrics/all_test_metrics.csv">40조건 TP/FP/FN/TN·AP·F1</a></p><figure><img src="figures/data_paths.svg" alt="자료별 실제 활용 경로"></figure>'
    body += '<h2 id="message">팀원에게 보낼 메시지 초안</h2><p><a href="팀원_공유_메시지.txt">텍스트 파일</a> · 전송은 하지 않았습니다.</p><div class="message">' + msg + '</div>'
    body += '<h2 id="limits">공유 전 확인할 사실</h2><p>711일의 I05 Gold와 L2G 반사도 시험은 서로 다른 제품입니다. ARD 대장 1,860건은 이 환경의 원본 픽셀 검수 완료를 의미하지 않습니다. 현재 분류 정답은 첫 피해 기록일이고 피해 규모 회귀는 다음 단계입니다. 구름 QC·실시간 제공시각·사건 독립 평가도 미완료입니다.</p><p>기존 1팀 결과, 예비 실험, 완료 실험은 원래 위치에 보존했습니다. 이 묶음에는 대용량 원본·전체 예측·인증 정보·개인 대화 원문을 포함하지 않았습니다.</p>'
    body += '<h2 id="originals">공유 범위와 원래 결과</h2><p>공유 ZIP 안에서 발표 문서·PPTX·PDF·그림·요약 지표·검증 기록을 열 수 있습니다. 전체 학습 모델과 오답 원본 파일은 실험 폴더에 보존했습니다.</p><p><a href="evidence/model_experiment_README.md">완료 실험 설명 사본</a> · <a href="evidence/ard_audit.json">7사건 영상 검수 기록</a> · <a href="metrics/all_test_metrics.csv">전체 조건 요약 지표</a></p>'
    (HERE / "index.html").write_text(document_html("DSDS4 발표 근거 자료", body, [("start", "먼저 열 자료"), ("result", "최신 결과"), ("message", "팀원 메시지"), ("limits", "확인할 사실"), ("originals", "공유 범위")]))
    (HERE / "README.md").write_text('''# DSDS 4팀 발표 근거 자료 — 2026-12-06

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
''')


def verify_and_package() -> None:
    pairs = read_csv(HERE / "metrics/paired_comparison.csv")
    real = [r for r in pairs if r["model"] != "dummy"]
    all_metrics = read_csv(HERE / "metrics/all_test_metrics.csv")
    assert len(pairs) == 20 and len(real) == 16 and len(all_metrics) == 40
    ap_up = sum(float(r["delta_AUPRC_AP"]) > 0 for r in real)
    errors_down = sum(int(r["combined_errors"]) < int(r["baseline_errors"]) for r in real)
    assert ap_up == 9 and errors_down == 14
    for r in pairs:
        assert r["same_keys"] == "True" and int(r["n"]) == 654856
    for r in all_metrics:
        assert sum(int(r[k]) for k in ["TN", "FP", "FN", "TP"]) == int(r["n"]) == 654856
    ngii = read_csv(HERE / "metrics/ngii_event_inventory.csv")
    assert sum(int(r["manifest_owned_image_count"]) for r in ngii) == 1860
    assert sum(int(r["event_linked_image_count"]) for r in ngii) == 1862
    assert sum(int(r["region_dong_rows"]) for r in ngii) == 5614
    broken = []
    local_targets = []
    generated_after_check = {HERE / "file_manifest.csv", HERE / "verification.json"}
    external_local_links = []
    checked = 0
    for p in [*HERE.glob("*.md"), *HERE.glob("*.html")]:
        text = p.read_text()
        targets = re.findall(r'(?:href|src)="([^"]+)"', text) if p.suffix == ".html" else re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', text)
        for target in targets:
            target = html.unescape(target)
            u = urlsplit(target)
            if u.scheme or target.startswith("#"):
                continue
            f = (p.parent / unquote(u.path)).resolve()
            local_targets.append(f)
            if not f.exists() and f not in generated_after_check:
                broken.append({"file": str(p.relative_to(HERE)), "target": target})
            if not f.is_relative_to(HERE):
                external_local_links.append({"file": p.name, "target": target, "portable_zip": False})
            checked += 1
    assert not broken, broken
    assert sha(HERE / "presentation/DSDS_위성결합_1팀설정일치_2024_2025.pptx") == EXPECTED_PPTX
    figures = []
    for p in (HERE / "figures").glob("*.png"):
        data = p.read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", data[16:24])
        assert width and height
        figures.append({"file": str(p.relative_to(HERE)), "width": width, "height": height})
    completion = json.loads((HERE / "evidence/model_completion.json").read_text())
    assert completion["status"] == "COMPLETE" and completion["cases"] == 40
    verification = {
        "status": "PASS", "date_kst": "2026-12-06", "scope": "Source copies, result arithmetic, branch ancestry, authored top-level Markdown/HTML local links; historical branch-document links retain original repository paths. No new model or observation processing",
        "paired_comparisons": 20, "nondummy_pairs": 16, "AP_improved": ap_up, "errors_reduced": errors_down,
        "model_conditions": 40, "evaluation_rows_per_year_per_condition": 654856,
        "contributor_rows": 4, "sources": 29, "links_checked": checked, "broken_local_links": broken,
        "repository_only_links": external_local_links, "png_assets": figures,
        "existing_pptx_sha256": EXPECTED_PPTX,
        "private_chat_images_not_distributed": True, "actual_messages_sent": False,
        "distribution_scope": "Prepared GitHub presentation package; remote commit state is verified separately after publication",
    }
    save_json(HERE / "verification.json", verification)
    files = [p for p in sorted(HERE.rglob("*")) if p.is_file() and p.name != "file_manifest.csv" and "__pycache__" not in p.parts]
    save_csv(HERE / "file_manifest.csv", [{"path": str(p.relative_to(HERE)), "bytes": p.stat().st_size, "sha256": sha(p)} for p in files])
    assert all(p.exists() for p in local_targets)
    archive = HERE.parent / "DSDS4_발표근거자료_20261206.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
        for p in [*files, HERE / "file_manifest.csv"]:
            z.write(p, str(Path(HERE.name) / p.relative_to(HERE)))
    with ZipFile(archive) as z:
        assert z.testzip() is None
    print(json.dumps({"status": "PASS", "folder": str(HERE), "zip": str(archive), "files": len(files) + 1,
                      "zip_bytes": archive.stat().st_size, "zip_sha256": sha(archive), "AP_improved": ap_up, "errors_reduced": errors_down,
                      "broken_links": len(broken)}, ensure_ascii=False))


if __name__ == "__main__":
    assemble_evidence()
    sources()
    diagram()
    make_html_and_index()
    verify_and_package()
