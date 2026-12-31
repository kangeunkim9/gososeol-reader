# 같은 모델에서 갈라져 나온 판독 모델 여럿의 가중치를 평균 내어 새 모델 파일로 저장한다(학습 없음, 2027-01-01).
# 이어서 배운 모델은 새 자료에는 나아지고 예전 자료에는 조금 나빠지기 쉬운데, 평균을 내면 둘 사이를 잡을 때가 많다. 효과는 eval_set.py로 재 봐야 안다.
# 쓰는 법(셀): AV_FROM=['p15','p16','p17']; AV_TAG='m1'; exec(requests.get(RAW + 'training/avg_models.py').text)
import os, torch
def average(states):
    out = {}
    for k, v in states[0].items():
        assert all(s[k].shape == v.shape for s in states), k
        out[k] = (sum(s[k].double() for s in states) / len(states)).to(v.dtype) if v.is_floating_point() else v.clone()
    return out
if not globals().get('AV_TEST'):
    MD = globals().get('AV_ROOT', '/content/drive/MyDrive/고소설_판독기') + '/1_모델/svtrv2_model_'
    C_ = [torch.load(MD + t + '.pt', map_location='cpu', weights_only=False) for t in AV_FROM]
    assert all(list(c['chars']) == list(C_[0]['chars']) and c['state'].keys() == C_[0]['state'].keys() for c in C_), '모델 구조가 다릅니다'
    torch.save({**C_[0], 'state': average([c['state'] for c in C_]), 'avg_of': list(AV_FROM)}, MD + AV_TAG + '.pt.tmp'); os.replace(MD + AV_TAG + '.pt.tmp', MD + AV_TAG + '.pt')
    print('평균 낸 모델', AV_TAG, '=', AV_FROM, flush=True)
