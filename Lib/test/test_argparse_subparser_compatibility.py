import argparse
import unittest


class TestSubparserCompatibility(unittest.TestCase):
    def test_custom_action_assigns_other_destination_to_default(self):
        class Reset(argparse.Action):
            def __call__(self, parser, namespace, values, option_string=None):
                namespace.flag = False

        parser = argparse.ArgumentParser()
        child = parser.add_subparsers().add_parser('run')
        child.add_argument('--flag', action='store_true')
        child.add_argument('--reset', action=Reset, nargs=0)

        namespace = argparse.Namespace(flag=True)
        result = parser.parse_args(['run', '--reset'], namespace=namespace)

        self.assertIs(result, namespace)
        self.assertIs(result.flag, False)

    def test_custom_action_mutates_other_destination_in_place(self):
        class AddItem(argparse.Action):
            def __call__(self, parser, namespace, values, option_string=None):
                namespace.items.append(values)

        parser = argparse.ArgumentParser()
        child = parser.add_subparsers().add_parser('run')
        default_items = []
        child.add_argument('--items', default=default_items)
        child.add_argument('--add-item', action=AddItem)

        namespace = argparse.Namespace(items=['caller'])
        result = parser.parse_args(['run', '--add-item', 'x'],
                                   namespace=namespace)

        self.assertIs(result, namespace)
        self.assertIs(result.items, default_items)
        self.assertEqual(result.items, ['x'])

    def test_unselected_subparser_does_not_read_namespace_property(self):
        class Namespace(argparse.Namespace):
            @property
            def unused(self):
                reads.append('unused')
                raise RuntimeError('read from an unselected subparser')

        reads = []
        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers()
        subparsers.add_parser('run').add_argument('--flag', default=10)
        subparsers.add_parser('other').add_argument('--unused')

        namespace = Namespace(flag=20)
        try:
            result = parser.parse_args(['run'], namespace=namespace)
        except RuntimeError as exc:
            self.fail(str(exc))

        self.assertIs(result, namespace)
        self.assertEqual(reads, [])
        self.assertNotIn('unused', vars(result))

    def test_explicit_child_store_replaces_caller_value(self):
        parser = argparse.ArgumentParser()
        child = parser.add_subparsers().add_parser('run')
        child.add_argument('--flag', default=10)

        namespace = argparse.Namespace(flag=20)
        result = parser.parse_args(['run', '--flag', '30'], namespace=namespace)

        self.assertIs(result, namespace)
        self.assertEqual(result.flag, '30')

    def test_missing_caller_destination_receives_child_default(self):
        parser = argparse.ArgumentParser()
        child = parser.add_subparsers().add_parser('run')
        child.add_argument('--flag', default=10)

        namespace = argparse.Namespace()
        result = parser.parse_args(['run'], namespace=namespace)

        self.assertIs(result, namespace)
        self.assertEqual(result.flag, 10)

    def test_no_caller_namespace_keeps_child_default_precedence(self):
        parser = argparse.ArgumentParser()
        parser.set_defaults(shared=1)
        child = parser.add_subparsers().add_parser('run')
        child.set_defaults(shared=2)
        child.add_argument('--flag', default=10)

        result = parser.parse_args(['run'])

        self.assertEqual(result, argparse.Namespace(shared=2, flag=10))

    def test_child_override_retains_parse_call_signature(self):
        class ChildParser(argparse.ArgumentParser):
            def _parse_known_args(self, arg_strings, namespace, intermixed):
                return super()._parse_known_args(
                    arg_strings, namespace, intermixed)

        parser = argparse.ArgumentParser()
        child = parser.add_subparsers(parser_class=ChildParser).add_parser('run')
        child.add_argument('--flag', default=10)

        namespace = argparse.Namespace(flag=20)
        result = parser.parse_args(['run', '--flag', '30'], namespace=namespace)

        self.assertIs(result, namespace)
        self.assertEqual(result.flag, '30')

    def test_builtin_count_and_append_keep_child_behavior(self):
        parser = argparse.ArgumentParser()
        child = parser.add_subparsers().add_parser('run')
        child.add_argument('-v', dest='verbose', action='count', default=0)
        child.add_argument('--item', action='append')

        namespace = argparse.Namespace(verbose=2, item=['a'])
        result = parser.parse_args(['run', '-v', '--item', 'b'],
                                   namespace=namespace)

        self.assertIs(result, namespace)
        self.assertEqual(result.verbose, 1)
        self.assertEqual(result.item, ['b'])
