import asyncio
import copy
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from agent import (ROOT, FixtureClient, FIXTURE_TOOL, compare, normalize, rank,
                   read_json, request_for, retrieve, validate_config)

CFG = read_json(ROOT / 'config.example.json')


class AgentTests(unittest.TestCase):
    def rows(self, domain='asana.com', scenario='success'):
        request = request_for(CFG, domain)
        payload = asyncio.run(FixtureClient(scenario).call_tool(FIXTURE_TOOL, request))
        return normalize(payload, request, 'evidence-01.json')

    def test_config(self):
        validate_config(CFG)
        cfg = copy.deepcopy(CFG)
        cfg['months'] = ['2026-08', '2026-10']
        with self.assertRaises(ValueError):
            validate_config(cfg)

    def test_change(self):
        x = compare(self.rows())
        self.assertEqual(x['absolute_change'], 700000)
        self.assertEqual(x['percentage_change'], '7.95')
        self.assertEqual(x['status'], 'complete')

    def test_zero_baseline(self):
        rows = self.rows()
        rows[0]['value'] = 0
        x = compare(rows)
        self.assertEqual(x['absolute_change'], 9500000)
        self.assertIsNone(x['percentage_change'])
        self.assertEqual(x['status'], 'zero_baseline')
        self.assertEqual(rank([x]), [])

    def test_real_zero_not_missing(self):
        rows = self.rows()
        rows[1]['value'] = 0
        x = compare(rows)
        self.assertEqual(x['percentage_change'], '-100.00')
        self.assertEqual(x['status'], 'complete')

    def test_missing(self):
        rows = self.rows('clickup.com', 'missing')
        self.assertIsNone(rows[1]['value'])
        self.assertEqual(rows[1]['status'], 'missing')
        x = compare(rows)
        self.assertIsNone(x['absolute_change'])
        self.assertIsNone(x['percentage_change'])
        self.assertEqual(rank([x]), [])

    def test_scope_mismatch(self):
        request = request_for(CFG, 'asana.com')
        payload = asyncio.run(FixtureClient('success').call_tool(FIXTURE_TOOL, request))
        payload['country'] = 'gb'
        with self.assertRaises(ValueError):
            normalize(payload, request, 'evidence-01.json')

    def test_duplicate_month(self):
        request = request_for(CFG, 'asana.com')
        payload = asyncio.run(FixtureClient('success').call_tool(FIXTURE_TOOL, request))
        payload['rows'].append(payload['rows'][0])
        with self.assertRaises(ValueError):
            normalize(payload, request, 'evidence-01.json')

    def test_both_reports_and_evidence(self):
        for scenario in ('success', 'missing'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                results = asyncio.run(retrieve(CFG, FixtureClient(scenario), 'fixture', out))
                report = (out / 'brief.md').read_text()
                self.assertIn('SYNTHETIC FIXTURE', report)
                self.assertEqual(len(results), 3)
                for x in results:
                    saved = read_json(out / x['evidence'])
                    values = [row['value'] for row in saved['response']['rows']]
                    self.assertEqual([x['previous'], x['current']], values)
                    self.assertIn(f"[{x['evidence']}]({x['evidence']})", report)
                    self.assertEqual(saved['arguments']['domain'], x['domain'])
                    for v in values:
                        self.assertIn('missing' if v is None else f'{v:,}', report)
                    if None not in values:
                        self.assertEqual(x['absolute_change'], values[1] - values[0])
                        pct = (Decimal(values[1] - values[0]) / Decimal(values[0])) * 100
                        self.assertEqual(Decimal(x['percentage_change']), round(pct, 2))
                        self.assertIn(f'{Decimal(x["percentage_change"]):+.2f}%', report)
                self.assertEqual([x['domain'] for x in rank(results)], CFG['domains'] if scenario=='success' else CFG['domains'][:2])
                if scenario == 'missing':
                    self.assertIn('clickup.com: 5,800,000 → missing visits.', report)
                    self.assertNotIn('-100.00%', report)


if __name__ == '__main__':
    unittest.main()
