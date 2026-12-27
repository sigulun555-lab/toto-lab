import json,re
T='/tmp/claude-0/s/896896059890/scratchpad/v2';W='/tmp/claude-0/s/896896059890/scratchpad/w'
d=json.load(open(T+'/v2.json'));P='data/overseas/predictions/round_1684_';j=json.dumps
A={"weights_note":"1X2はO60%・M25%・V15%で加重平均。長期検証で優れるオッズを軸にし、今季はモデルも健闘しているためMを25%とした。欠場は多くがオッズに織り込み済みとみて、リーズ・ハル・サンダーランドの相手側へ約1ポイント前後だけ手動で調整。GOAL3はVとMのほぼ半々を基準に、1X2のオッズと整合するよう目分量で補正。","toto_1_0_2":[[0.432,0.283,0.285],[0.205,0.248,0.547],[0.183,0.218,0.599],[0.212,0.236,0.552],[0.200,0.210,0.590],[0.505,0.279,0.216],[0.431,0.274,0.295],[0.279,0.237,0.484],[0.120,0.180,0.700],[0.438,0.261,0.301]],"GOAL3":{"アストンヴィラ":[0.235,0.345,0.258,0.162],"リーズ":[0.315,0.372,0.210,0.103],"ハル":[0.335,0.370,0.200,0.095],"リヴァプール":[0.185,0.315,0.275,0.225],"コヴェントリー":[0.295,0.365,0.213,0.127],"チェルシー":[0.125,0.255,0.275,0.345]}}
for v in A['toto_1_0_2']+list(A['GOAL3'].values()): assert abs(sum(v)-1)<.0015,v
B={'round':1684,'version':'v2','deadlineJST':'2026-12-26 19:00','marketDisplayed':d['at'],'savedAt':d['now']}
MU=json.load(open(P+'Muse_v2.json'));s=open(W+'/engine_new51.html').read();ed=[]
def cut(k):
    i=s.index(k)+len(k);return json.JSONDecoder().raw_decode(s[i:])[0]
g3=cut('"1684": ');t=cut("'1684': ")
for x,(n,q),av in zip([x for m in g3['matches'] for x in m['sides']],d['g'].items(),A['GOAL3'].values()):
    ed.append(('"market": %s, "claude": %s'%(j(x['market']),j(x['claude'])),'"market": %s, "claude": %s, "muse": %s, "museInd": false, "adv": %s'%(j(q['market']),j(q['claude']),j(MU['GOAL3_buckets_0_1_2_3plus'][n]),j(av))));print(x['name'],n)
for x,q,ad,mu in zip(t['matches'],d['ms'],A['toto_1_0_2'],MU['mini_1_0_2']):
    f='"market": %s, "claude": %s, "claudeModel": %s';ed.append((f%(j(x['market']),j(x['claude']),j(x['claudeModel'])),(f+', "muse": %s, "museInd": false, "adv": %s')%(j(q['market']),j(q['claude']),j(q['model']),j(mu),j(ad))));print(x['home'],q['home_jp'])
h='17:31';u=lambda p:f"{d['tot'][p]/1e4:.1f}万票";inj='負傷・出場停止は12/26に確認しましたが、計算には入れていません（Opus総合だけが参考にしています）'
n1=g3['note'];n2=t['note']
N1=f"第1684回のtotoGOAL3のv2（最終）です（海外プレミア3試合・6チーム）。市場は12/26 {h}表示の公式投票率（約{u('totoGOAL3')}）です。Claude v2はポアソンモデル30%＋市場70%（研究用・未検証）。試合結果は12/26に取り直しました。{inj}。GPTの予想は無く、Museはモデル単独の値でClaudeと同じ計算モデルのため参考表示です。買い目は市場とClaudeの2つで判定します。"
N2=f"第1684回のv2（最終）です（mini toto A組5試合＋B組5試合・すべてプレミア。この回はtoto13の販売がなく、mini toto A/BとGOAL3のみです）。市場は12/26 {h}表示の公式投票率（mini A 約{u('mini toto A組')}・B 約{u('mini toto B組')}）です。Claude v2はポアソンモデル30%＋市場70%、Claudeモデルのみは市場なし。研究用で、採用ラインには届いていません。試合結果は12/26に取り直しました。{inj}。GPTの予想は無く、Muse v2はClaudeと同じ計算モデル＋16:13の投票率のため参考表示です。買い目は市場とClaudeで判定します。"
ed+=[(n1,N1),(n2,N2),('"market": "12/25 13:42表示"',f'"market": "12/26 {h}表示"'),('"market": "12/25 13:42 JST"',f'"market": "12/26 {h} JST"'),('"label": "第1684回（海外・totoGOAL3・3試合）v1更新版"','"label": "第1684回（海外・totoGOAL3・3試合）v2"'),('"label": "第1684回（海外mini A＋B）v1更新版"','"label": "第1684回（海外mini A＋B）v2"'),('第1684回（海外プレミア・10試合）v1更新版"','第1684回（海外プレミア・10試合）v2"'),('"claudeLabel": "Claude v1（ポアソン30%＋市場70%・市場込み）"','"claudeLabel": "Claude v2（ポアソン30%＋市場70%・市場込み）"')]
ed.append(("['Muse（独自モデル）', side.muse","[side.museInd === false ? 'Muse（Claudeと同じ計算モデル・参考）' : 'Muse（独自モデル）', side.muse"))
i=s.index("'1684': ");
for x,y in ed:
    c=s.count(x)
    if c!=1:
        k=x; print('count',c,x[:70])
        if 'claudeLabel' in x:
            a=t['gptLabel'];p=s.index(x,i);o=s[s.rfind('"market": "12/26',0,p):p+len(x)];assert s.count(o)==1;ed[ed.index((x,y))]=(o,o.replace('Claude v1','Claude v2'));s=s.replace(o,o.replace('Claude v1','Claude v2'));continue
        raise SystemExit('stop')
    s=s.replace(x,y)
open(W+'/engine_new52.html','w').write(s);json.dump([{'old_text':x,'new_text':y} for x,y in ed],open(T+'/edits.json','w'),ensure_ascii=False)
