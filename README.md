# QuickCAD Viewer

**가볍고 빠른 STEP/STP/STL/IGES 3D CAD 파일 뷰어**

> 대한기계학회 IT지능융합부문 2026 춘계학술대회 - 제1회 Vibe Coding 경진대회 출전작

---

## 기획

### 해결하려는 문제

STL 뷰어는 무료로 쉽게 구할 수 있지만, **STEP/STP 파일을 빠르게 볼 수 있는 가벼운 뷰어는 구하기 어렵습니다.** 기계공학 분야에서 STEP 파일은 가장 널리 사용되는 3D CAD 교환 포맷이지만, 이를 확인하려면 대부분 무거운 상용 CAD 소프트웨어(CATIA, SolidWorks, Fusion 360 등)를 실행해야 합니다.

### 목표

- 설치 없이 바로 실행 가능한 **경량 STEP/STL 뷰어**
- 더블클릭으로 파일을 열고, 마우스만으로 자유롭게 3D 모델을 탐색
- 1시간 30분 내 Vibe Coding으로 완성

---

## 구성물 (주요 기능)

| 기능 | 설명 |
|------|------|
| **다중 포맷 지원** | STEP (.step, .stp), STL (.stl), IGES (.iges, .igs) |
| **마우스 조작** | 좌클릭 드래그 = 회전, 우클릭 드래그 = 이동, 스크롤 = 줌 |
| **뷰 큐브** | 우측 상단 정육면체 클릭으로 시점 전환 (Front, Top, Right 등) |
| **표시 모드** | Shaded / Wireframe 전환 (S, W 키) |
| **메쉬 에지 토글** | M 키로 메쉬 선 표시 ON/OFF |
| **뷰 방향 단축키** | Ctrl+0 (Iso), Ctrl+1 (Top), Ctrl+2 (Front), Ctrl+3 (Right) |
| **드래그앤드롭** | 파일을 창에 끌어다 놓으면 바로 열기 |
| **로딩 시간 표시** | 상태바에 파일 정보 및 로딩 시간 표시 |

---

## 실현 방법

### 기술 스택

| 레이어 | 기술 | 역할 |
|--------|------|------|
| **CAD 파싱 엔진** | OpenCascade (pythonocc-core) | STEP/STL/IGES 파일 파싱 및 BREP 형상 생성 |
| **3D 렌더링** | OpenCascade AIS + OpenGL | BREP 형상을 직접 렌더링 (별도 메쉬 변환 불필요) |
| **GUI 프레임워크** | PyQt5 | 윈도우, 메뉴, 이벤트 처리 |
| **뷰 큐브** | AIS_ViewCube | 클릭으로 시점 전환, 애니메이션 지원 |
| **패키징** | PyInstaller | 단독 실행 가능한 exe 생성 |

### AI 도구 활용 과정

- **Claude Code** (Anthropic)를 사용하여 전체 코드를 생성
- 자연어로 기능을 지시하고, 코드 생성 → 테스트 → 수정의 반복
- 단일 파일 약 540줄로 완성

### 핵심 설계 결정

1. **OpenCascade 직접 렌더링**: STEP 파일의 BREP 형상을 삼각형 메쉬로 변환하지 않고 직접 렌더링하여 속도와 품질을 확보
2. **qtViewer3d 오버라이드**: 기본 마우스 조작(우클릭=줌)을 우클릭=Pan으로 변경하여 직관적인 조작 구현
3. **뷰 큐브 애니메이션**: QTimer로 60fps 프레임 업데이트하여 부드러운 시점 전환

---

## 결과

### 실행 화면

프로그램 실행 후 File > Open (Ctrl+O) 또는 드래그앤드롭으로 CAD 파일을 엽니다.

```
+-----------------------------------------------+
|  File  View                                    |
+-----------------------------------------------+
|                                         [View  |
|                                          Cube] |
|           3D CAD Model                         |
|           (Shaded View)                        |
|                                                |
|  X──Y                                          |
|  |                                             |
|  Z                                             |
+-----------------------------------------------+
|  filename.step | STEP | 파트 3개 | 0.45초       |
+-----------------------------------------------+
```

### 조작 방법

| 입력 | 동작 |
|------|------|
| 좌클릭 드래그 | 회전 |
| 우클릭 드래그 | 이동 (Pan) |
| 휠 스크롤 | 줌 인/아웃 |
| 가운데 버튼 드래그 | 이동 (Pan) |
| 뷰 큐브 면 클릭 | 해당 방향 뷰 전환 |
| `F` | 전체 보기 (Fit All) |
| `S` | Shaded 모드 |
| `W` | Wireframe 모드 |
| `M` | 메쉬 에지 표시 토글 |
| `Ctrl+O` | 파일 열기 |

---

## 특장점

1. **STEP 파일 네이티브 지원**: 대부분의 무료 뷰어가 STL만 지원하는 반면, STEP/STP 파일을 직접 파싱하고 렌더링
2. **빠른 로딩**: OpenCascade의 BREP 직접 렌더링으로 별도 메쉬 변환 없이 빠르게 표시
3. **직관적 조작**: 상용 CAD 소프트웨어와 유사한 마우스 조작 (회전/이동/줌)
4. **뷰 큐브**: 클릭 한 번으로 원하는 시점으로 부드럽게 전환
5. **단일 파일 구조**: cad_viewer.py 하나로 전체 프로그램 동작
6. **드래그앤드롭**: 파일 탐색기에서 끌어다 놓기만 하면 열림

---

## 한계점

1. **STEP 색상 미지원**: 일부 STEP 파일에서 XDE(색상 정보) 파싱 시 크래시가 발생하여, 현재 단색으로 표시 (안정성 우선)
2. **대용량 어셈블리**: 수천 개 파트로 구성된 대형 어셈블리는 로딩 시간이 길어질 수 있음
3. **exe 용량**: OpenCascade 종속성으로 인해 패키징 시 exe 크기가 큼 (~500MB+)
4. **한글 경로**: 일부 환경에서 한글이 포함된 파일 경로 인식 문제 가능성

---

## Todo (향후 개선 방향)

- [ ] STEP 파일 색상(XDE) 안정적 지원 — 별도 프로세스에서 색상 파싱 후 적용
- [ ] 어셈블리 트리 뷰 — 좌측 패널에 파트 목록 표시 및 개별 선택
- [ ] 치수 측정 도구 — 두 점/면 사이 거리 측정
- [ ] 단면 보기 (Cross Section) — 클리핑 플레인으로 내부 구조 확인
- [ ] 스크린샷 저장 — 현재 뷰를 PNG로 내보내기
- [ ] 다크 모드 — 배경색 테마 전환
- [ ] 최근 파일 목록 — File 메뉴에 최근 열었던 파일 표시
- [ ] OBJ/PLY 포맷 추가 지원

---

## 설치 및 실행 방법

### 요구 사항

- Windows 10/11
- Python 3.11+
- Anaconda/Miniconda

### 설치

```bash
# 1. 저장소 클론
git clone https://github.com/dongilc/quickcad-viewer.git
cd quickcad-viewer

# 2. conda 환경 생성 및 패키지 설치
conda create -n cadviewer python=3.11 -y
conda activate cadviewer
conda install -c conda-forge pythonocc-core pyqt -y
```

### 실행

```bash
python cad_viewer.py
```

### exe 패키징 (선택)

```bash
pip install pyinstaller
pyinstaller --onedir --windowed --name "QuickCAD_Viewer" --collect-data OCC cad_viewer.py
```

`dist/QuickCAD_Viewer/` 폴더가 생성되며, 내부의 `QuickCAD_Viewer.exe`를 실행하면 됩니다.

---

## 프로젝트 구조

```
quickcad-viewer/
├── cad_viewer.py       # 메인 프로그램 (단일 파일)
├── README.md           # 프로젝트 보고서
├── requirements.txt    # 패키지 목록
└── LICENSE             # 라이선스
```

---

## 라이선스

MIT License

---

*이 프로젝트는 Vibe Coding으로 제작되었습니다. (AI: Claude Code by Anthropic)*
