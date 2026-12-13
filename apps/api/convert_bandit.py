import json, sys
with open('bandit-results.json') as f:
    data = json.load(f)
sarif = {
    'version': '2.1.0',
    '$schema': 'https://json.schemastore.org/sarif-2.1.0.json',
    'runs': [{
        'tool': {'driver': {'name': 'Bandit', 'version': '1.9.4', 'informationUri': 'https://bandit.readthedocs.io/'}},
        'results': []
    }]
}
for result in data.get('results', []):
    sarif['runs'][0]['results'].append({
        'ruleId': result['test_id'],
        'level': 'warning' if result['issue_severity'] == 'LOW' else 'error',
        'message': {'text': result['issue_text']},
        'locations': [{
            'physicalLocation': {
                'artifactLocation': {'uri': result['filename']},
                'region': {'startLine': result['line_number']}
            }
        }]
    })
with open('bandit-results.sarif', 'w') as f:
    json.dump(sarif, f, indent=2)
