import json
import tempfile
import unittest
from pathlib import Path

import collect


class CodexRolloutTest(unittest.TestCase):
    def test_collects_descendants_and_keeps_parent_peak(self):
        def write(path, rows):
            path.write_text(''.join(json.dumps(row) + '\n' for row in rows))

        def usage(response_id, input_tokens, output_tokens):
            return {'type': 'token_usage_record', 'payload': {
                'response_id': response_id, 'usage': {
                    'input_tokens': input_tokens, 'cached_input_tokens': 5,
                    'output_tokens': output_tokens,
                },
            }}

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sessions = root / 'sessions' / '2026' / '12' / '10'
            sessions.mkdir(parents=True)

            def rollout(thread, parent, rows):
                source = {'subagent': {'thread_spawn': {'parent_thread_id': parent}}} if parent else 'exec'
                write(sessions / f'{thread}.jsonl', [
                    {'type': 'session_meta', 'payload': {'id': thread, 'source': source}},
                    *rows,
                ])

            parent_call = usage('a', 40, 3)
            legacy = {'type': 'event_msg', 'payload': {'type': 'token_count', 'info': {
                'last_token_usage': parent_call['payload']['usage'],
            }}}
            rollout('parent', None, [parent_call, legacy])
            rollout('child', 'parent', [parent_call, usage('b', 100, 8)])
            rollout('grandchild', 'child', [usage('c', 60, 4)])
            rollout('other', 'unknown', [usage('d', 200, 10)])
            stream = root / 'run.jsonl'
            write(stream, [{'type': 'thread.started', 'thread_id': 'parent'}])
            metadata = root / 'run.meta.json'
            metadata.write_text(json.dumps({'id': 'run', 'agent': 'codex'}))

            collect.capture_codex(stream, root / 'sessions')
            row = collect.row(metadata)
            self.assertEqual(row['calls'], 3)
            self.assertEqual(row['in'] + row['cache_r'], 200)
            self.assertEqual(row['peak_in'], 40)
            self.assertEqual(row['last_out'], 3)

    def test_legacy_parent_rollout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            event = {'type': 'event_msg', 'payload': {'type': 'token_count', 'info': {
                'last_token_usage': {'input_tokens': 40, 'cached_input_tokens': 5, 'output_tokens': 3},
            }}}
            (root / 'run.rollout.jsonl').write_text(json.dumps(event) + '\n')
            calls, *_ = collect.parse_codex(root / 'run.jsonl')
            self.assertEqual([(c['in'], c['cache_r'], c['out']) for c in calls], [(35, 5, 3)])


if __name__ == '__main__':
    unittest.main()
