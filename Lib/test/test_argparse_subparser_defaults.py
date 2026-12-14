import argparse
from types import SimpleNamespace
import unittest


class SubparserDefaultsTests(unittest.TestCase):
    def test_subparser_namespace_precedence(self):
        parser = argparse.ArgumentParser()
        subparser = parser.add_subparsers().add_parser('run')
        subparser.add_argument('--flag', type=int, default='10')

        for saved, options, expected in (
            (20, [], 20),
            (None, [], None),
            (0, [], 0),
            (20, ['--flag=15'], 15),
            (20, ['--flag=10'], 10),
        ):
            with self.subTest(saved=saved, options=options):
                namespace = argparse.Namespace(flag=saved)
                result = parser.parse_args(['run', *options], namespace)
                self.assertIs(result, namespace)
                self.assertEqual(result.flag, expected)

        for namespace_type in (argparse.Namespace, SimpleNamespace):
            with self.subTest(namespace_type=namespace_type):
                namespace = namespace_type()
                result = parser.parse_args(['run'], namespace)
                self.assertIs(result, namespace)
                self.assertEqual(getattr(result, 'flag'), 10)
                self.assertEqual(vars(result), {'flag': 10})

        parser.add_argument('--query')
        subparser.add_argument('--query')
        parser.set_defaults(handler='root')
        subparser.set_defaults(handler='run')
        for root_options in ([], ['--query=root']):
            with self.subTest(root_options=root_options):
                result = parser.parse_args([*root_options, 'run', '--query=leaf'])
                self.assertEqual(result.query, 'leaf')
                self.assertEqual(result.handler, 'run')

        leaf = subparser.add_subparsers().add_parser('leaf')
        leaf.add_argument('--flag', type=int, default=30)
        for saved, options, expected in ((20, [], 20), (20, ['--flag=30'], 30)):
            with self.subTest(nested=saved, options=options):
                namespace = argparse.Namespace(flag=saved)
                result = parser.parse_args(['run', 'leaf', *options], namespace)
                self.assertIs(result, namespace)
                self.assertEqual(result.flag, expected)


if __name__ == '__main__':
    unittest.main()
