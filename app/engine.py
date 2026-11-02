"""可解释的教学规则引擎；不提供医学诊断或概率排名。"""
import json
from pathlib import Path

RULES = json.loads((Path(__file__).resolve().parents[1] / 'data/rules.json').read_text(encoding='utf-8'))
ALIASES = {'发热': '发烧', '高热': '高烧', '咽痛': '喉咙痛'}
INTERMEDIATE = {r['conclusion'] for r in RULES if r['kind'] == '中间结论'}
SYMPTOMS = sorted({s for r in RULES for s in r['conditions']} - INTERMEDIATE)
NOTICE = '仅用于展示课程规则推理；规则未经临床验证，不构成诊断、用药建议或疾病排除依据。身体不适请咨询医疗专业人员。'

def infer(symptoms):
    normalized = sorted({ALIASES.get(s.strip(), s.strip()) for s in symptoms})
    unknown = sorted(set(normalized) - set(SYMPTOMS))
    if unknown:
        raise ValueError('不支持的症状：' + '、'.join(unknown))
    facts, fired, trace = set(normalized), set(), []
    while True:
        changed = False
        for rule in RULES:
            if rule['id'] not in fired and set(rule['conditions']) <= facts:
                fired.add(rule['id'])
                facts.add(rule['conclusion'])
                trace.append({k: rule[k] for k in ('id', 'conditions', 'conclusion', 'kind', 'source')})
                changed = True
        if not changed:
            break
    candidates = sorted({r['conclusion'] for r in RULES if r['id'] in fired and r['kind'] == '疾病'})
    return {'symptoms': normalized, 'candidates': candidates, 'trace': trace,
            'status': 'matched' if candidates else 'insufficient',
            'message': '以下名称仅为教学规则命中结果，无概率排序。' if candidates else '现有教学规则未匹配；这不表示健康或排除疾病。',
            'notice': NOTICE}
