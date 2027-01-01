# 공용 노트북 '판독기_공용실행'이 부르는 일감. 할 일을 바꿀 때 이 파일만 고쳐 main에 올린다(사이트를 바꾸는 일은 넣지 않는다).
# 노트북이 미리 해 두는 것: 드라이브 연결, RAW(이 커밋의 주소). 끝나면 노트북이 런타임을 끊는다.
# 2027-01-01: '일〃은'을 '일일은〃'으로 읽는 것을 규칙으로 바로잡으면 나아지는지 재기
import subprocess, sys, requests, torch
assert torch.cuda.is_available(), '런타임 유형을 GPU로 바꿔 주세요'
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rapidfuzz'], check=False)
RM_RAW = RAW; RM_TAG = 'm2'
_r = requests.get(RAW + 'training/probes/rep_order_probe.py', timeout=60); _r.raise_for_status(); exec(_r.text, globals())
