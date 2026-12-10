# 스내처 (세가 새턴 일본판) 한글 패치

スナッチャー 의 시험 단계(v0.9) 한글 패치입니다. 배포 묶음(xdelta)은 릴리즈에 있습니다.

- 적용 대상: Snatcher (Japan) 의 트랙 1
- 원본 md5: `FD6C0438987FCBC8F520EFEED54B37A5`

## 폴더

- `tools/` — VM 대사 추출·재조립·한글 글꼴·그림 글자·음성 자막 훅·한글 자판·배포 스크립트 (`poc.py` 빌더, `tr_merge.py` 번역 병합, `vsub.py` 음성 자막, `kbhook.py` 한글 자판, `make_dist.py` 배포 묶음)
- `work/tr/` — 병합된 번역(ko.tsv)·손 수정(manual.tsv)·입력 퀴즈 정답표
- `work/vsub/` — 음성 자막 번역·시간표
- `docs/` — 조사·작업 기록

원본 게임 데이터(ROM·그림·음성·영상)는 들어 있지 않습니다.
