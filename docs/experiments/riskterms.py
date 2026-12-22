"""Rough keyword count: which architectural concepts the risk descriptions mention, per catalogue.
Regex matching on short texts, so approximate.

Run from the repo root:
  .venv/bin/python docs/experiments/riskterms.py staging/risks/risks.csv
"""
import csv, re, sys
from collections import defaultdict
rows=list(csv.DictReader(open(sys.argv[1],encoding='utf-8-sig')))
T = {
 # Data
 "PersonalData": r"personal (data|information)|\bpii\b|privacy|private information|identifiable|likeness|biometric|consent",
 "SensitivePersonalData/SpecialCat": r"sensitive (data|information|personal)|health|biometric|sexual orientation|racial|ethnic|religio",
 "TrainingData": r"training data|train(ed|ing) (on|with)|dataset|data poison|fine-tun",
 "UserInput/Prompt": r"\bprompt|user input|input(s)? (to|from)|query|queries",
 "SystemPrompt": r"system prompt|instructions? (given|provided) to the model|prompt leak",
 "ExternalData/untrusted input": r"external (data|source|content)|third[- ]party (data|content)|untrusted|web (content|page)|document",
 "RetrievedContext/KnowledgeSource": r"retriev|\brag\b|knowledge (base|source)|vector|embedding",
 "GeneratedContent/Output": r"output|generated (content|text|code|image|media)|generat(e|es|ing) (content|text|code|images?)",
 "Credential/secret": r"credential|password|secret|api key|token",
 "Code (generated/executable)": r"\bcode\b|executable|script",
 "Copyrighted/IP data": r"copyright|intellectual property|\bip\b|licen[cs]e|proprietary|confidential",
 "Synthetic media (deepfake)": r"deepfake|synthetic (media|image|video|voice)|impersonat|voice clon",
 # Model
 "GenerativeModel": r"generative|genai|gen ai|content generation",
 "LLM/FoundationModel": r"\bllm|language model|foundation model|general[- ]purpose",
 "PretrainedModel/third-party model": r"pre-?trained|third[- ]party model|open[- ]source model|model (supply|provenance)|supply chain",
 "ModelWeights/parameters": r"weights|parameters|model (extraction|theft|stealing)|model inversion",
 # Process
 "Train/FineTune": r"\btrain(ing)?\b|fine-tun|retrain",
 "Prediction/Decision": r"decision|classif|predict|scor(e|ing)|recommend|assess",
 "Ranking": r"rank|recommend",
 "Planning/agentic": r"\bplan|autonom|agentic|\bagents?\b",
 "ToolInvocation/Action": r"tool|plugin|function call|execut(e|ion)|api call|action(s)? (in|on) the|take actions",
 "Guardrail/Filter": r"guardrail|filter|moderat|safety (mechanism|measure)|content polic",
 "Retrieval": r"retriev|\brag\b|search",
 "Monitoring/Oversight (human)": r"oversight|human[- ]in[- ]the[- ]loop|monitor|review",
 # Agent
 "Agent: human user/operator": r"\busers?\b|operator|developer|deployer",
 "Agent: AI agent": r"ai agent|autonomous agent|agentic|multi-agent",
 "Agent: attacker/adversary": r"attack|adversar|malicious|bad actor|threat actor",
 "Agent: affected person (subject)": r"individual|people|person|group|communit|vulnerable|children",
}
cat=defaultdict(lambda: defaultdict(list))
for r in rows:
    txt=(r['name']+' '+r.get('description','')).lower()
    src=r['catalogue'] if 'catalogue' in r else r['nexus_id'].split('-')[0]
    for k,p in T.items():
        if re.search(p,txt): cat[k][src].append(r['name'])
for k in T:
    n=sum(len(v) for v in cat[k].values())
    print(f"{n:3}  {k:38} " + "  ".join(f"{s}:{len(v)}" for s,v in sorted(cat[k].items())))
