import argparse
import unittest


class TestInheritedSubparserNamespace(unittest.TestCase):
    def test_inherited_subparser_preserves_caller_value(self):
        parent = argparse.ArgumentParser(add_help=False)
        child = parent.add_subparsers().add_parser('run')
        child.add_argument('--flag', default=10)
        parser = argparse.ArgumentParser(parents=[parent])

        namespace = argparse.Namespace(flag=20)
        result = parser.parse_args(['run'], namespace=namespace)

        self.assertIs(result, namespace)
        self.assertEqual(result.flag, 20)

    def test_parse_known_args_preserves_caller_value_and_extras(self):
        parser = argparse.ArgumentParser()
        child = parser.add_subparsers().add_parser('run')
        child.add_argument('--flag', default=10)

        namespace = argparse.Namespace(flag=20)
        result, extras = parser.parse_known_args(
            ['run', '--unknown'], namespace=namespace)

        self.assertIs(result, namespace)
        self.assertEqual(result.flag, 20)
        self.assertEqual(extras, ['--unknown'])
