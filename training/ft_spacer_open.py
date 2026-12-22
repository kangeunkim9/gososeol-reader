# 띄어쓰기 모델 D(넓은 합성곱, train_spacer_pat.py의 SP_ARCH='deep')를 1권 첫머리 문장으로 짧게 이어 학습한다 (2026-12-22)
# 이용자가 1권 첫 면을 많이 올리는데 제목·권차·시대가 이어지는 첫 줄(권지일 대명 영낙 년간에)을 자주 틀려서 만듦
# 자료: sp_gagye_synth.py의 make(가계 소개), make_open(제목+권차+시대+가계 소개). D1이 첫머리 문장을 넣은 것, D0은 넣지 않은 비교용
SP_DIR=globals().get('SP_DIR','./'); SP_REPO=globals().get('SP_REPO','/home/claude/bangakbon-reader'); SP_VOCAB='spacer_vocab.json'; SP_PATW=1.0; SP_ORTH=0; SP_ARCH='deep'
SP_MIX=[('sp_train4_u.txt.gz',.53),('g_train_u.txt.gz',.43),('gagye_train.txt.gz',.04),('open_train.txt.gz',.04)]
src=open(SP_REPO+'/training/train_spacer_pat.py').read()
i=src.index("T = globals().get('SP_T'"); exec(src[:i])
import math
def ft(name,pr,steps=1000,lr=4e-4):
    global random
    np.random.seed(5); random.seed(5); torch.manual_seed(5)
    m.load_state_dict(torch.load('m_D.pt')['state']); m.train()
    pr=np.array(pr)/sum(pr); op=torch.optim.AdamW(m.parameters(),lr,weight_decay=1e-4); L=nn.BCEWithLogitsLoss()
    t=time.time()
    for st in range(1,steps+1):
        for g in op.param_groups: g['lr']=lr*min(1,st/50)*(.5+.5*math.cos(math.pi*st/steps))
        xs=[];ys=[]
        for s_ in np.random.choice(4,32,p=pr):
            (X,Y,W),_=streams[s_]; a=np.random.randint(0,len(X)-512); xs.append(X[a:a+512]); ys.append(Y[a:a+512])
        x=torch.from_numpy(np.stack(xs)); y=torch.from_numpy(np.stack(ys))
        if random.random()<.3: x=torch.where(torch.rand(x.shape)<.03,torch.ones_like(x),x)
        l=L(m(x),y); op.zero_grad(); l.backward(); op.step()
        if st%200==0: print(name,st,round(l.item(),4),int(time.time()-t),flush=True)
    m.eval(); torch.save({'state':m.state_dict(),'vocab':V},f'm_{name}.pt')
    torch.onnx.export(m,torch.zeros(1,64,dtype=torch.long),f'm_{name}.onnx',input_names=['x'],output_names=['y'],dynamic_axes={'x':{1:'t'},'y':{1:'t'}},opset_version=17)
    import onnx; mo=onnx.load(f'm_{name}.onnx'); mo.ir_version=8; onnx.save(mo,f'm_{name}.onnx',save_as_external_data=False); print('저장',name,flush=True)
ft('D1',[.50,.41,.04,.05]); ft('D0',[.53,.43,.04,0])
