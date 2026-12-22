"""Build patterns.json (one row per group, with share and lift) from a whole-system grouping output folder.

Run from the repo root, after group_whole_system_example.py:
  .venv/bin/python -I docs/experiments/group_patterns_data.py docs/experiments/group_whole_system_rerun_min2 \
      docs/experiments/group_whole_system_rerun_min2/patterns.json
"""
import csv,json,collections,sys
D=sys.argv[1]
R={r['nexus_id']:r for r in csv.DictReader(open('staging/risks/risks.csv',encoding='utf-8-sig'))}
import os
PF=(json.load(open(f'{D}/provenance.json'))['profiles_file'] if os.path.exists(f'{D}/provenance.json')
    else 'profile_kg/llm_profile/output_rerun_20261217/profiles/profiles.jsonl')  # the profiles the grouping used
P=[json.loads(l) for l in open(PF)]
named=collections.Counter(r['risk_id'] for p in P for r in p['answer']['risks'])
CONF={(p['incident_id'],r['risk_id']):r['confidence'] for p in P for r in p['answer']['risks']}
N=len(P)
TIER={p['incident_id']:p.get('integration',{}).get('tier','') for p in P}
S={(r['branch'],r['system']):r for r in csv.DictReader(open(f'{D}/systems.csv'))}
G=list(csv.DictReader(open(f'{D}/groups.csv')))
rows=[]
for g in G:
    s=S[(g['branch'],g['system'])]; n=int(g['number_of_incidents']); m=int(s['members'])
    dfn=len(s['defined_by'].split()); explicit=g.get('basis')=='defining'
    share=n/(dfn if explicit else m); base=named[g['risk_id']]/N
    rows.append(dict(b=g['branch'][:2].upper(),sys=g['system'],desc=s['description'],mem=m,defn=len(s['defined_by'].split()),
        par=s['parents'],exids=g['explicit_incidents'].split(),allids=sorted(set(g['incidents'].split())|set(g['explicit_incidents'].split())),sup=int(g.get('members_naming_risk') or n),ex=explicit,risk=g['risk_id'],name=R[g['risk_id']]['name'],url=R[g['risk_id']]['source_url'],unote=R[g['risk_id']]['source_url_note'],cat=R[g['risk_id']]['catalogue'],n=n,
        share=round(share,3),lift=round(share/base,2),inc=g['incidents']))
for r in rows:
    r['exn'] = len(r['exids']); r['con'] = r['sup'] - r['exn']
    r['cf'] = {i: CONF.get((i, r['risk']), '') for i in r['allids']}
    r['tr'] = {i: TIER[i] for i in r['allids'] if TIER.get(i) in ('B', 'C')}  # integrated profiles: tier B/C marks
json.dump(rows,open(sys.argv[2],'w'))
arch=[r for r in rows if r['b']=='AR']
print(len(rows),'groups;',sum(r['lift']>=2 for r in rows),'with lift>=2;',sum(r['lift']>=2 for r in arch),'arch')
print('risks with any group lift>=2:',len({r['risk'] for r in rows if r['lift']>=2}))
