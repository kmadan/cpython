import argparse
import unittest


class CallerSubparserNamespaceTests(unittest.TestCase):
    def make_parser(self, *, default=10, value_type=int):
        parser = argparse.ArgumentParser()
        parser.add_argument("--flag", type=value_type, default=99)
        child = parser.add_subparsers().add_parser("child")
        child.add_argument("--flag", type=value_type, default=default)
        child.add_argument("--other")
        return parser, child

    def test_parse_args_preserves_caller_value_and_identity(self):
        parser, _ = self.make_parser()
        namespace = argparse.Namespace(flag=20)

        result = parser.parse_args(["child"], namespace)

        self.assertIs(result, namespace)
        self.assertEqual(result.flag, 20)

    def test_parse_known_args_preserves_caller_value_and_extra_order(self):
        parser, _ = self.make_parser()
        namespace = argparse.Namespace(flag=20)
        arguments = [
            "child", "--before", "first", "--other", "known", "--after", "last",
        ]

        result, extras = parser.parse_known_args(arguments, namespace)

        self.assertIs(result, namespace)
        self.assertEqual(result.other, "known")
        self.assertEqual(extras, ["--before", "first", "--after", "last"])
        self.assertEqual(result.flag, 20)

    def test_no_caller_child_default_precedence(self):
        parser, _ = self.make_parser()
        result = parser.parse_args(["--flag", "20", "child"])
        self.assertEqual(result.flag, 10)

    def test_no_caller_explicit_child_precedence(self):
        parser, _ = self.make_parser()
        result = parser.parse_args(["--flag", "20", "child", "--flag", "30"])
        self.assertEqual(result.flag, 30)

    def run_custom_action(self, update, *, default=None, namespace=None):
        calls = []

        class Update(argparse.Action):
            def __call__(self, parser, namespace, values, option_string=None):
                calls.append(type(namespace))
                update(namespace)
                setattr(namespace, self.dest, values)

        parser, child = self.make_parser()
        child.set_defaults(state=default)
        child.add_argument("--update", action=Update)
        result = parser.parse_args(["child", "--update", "applied"], namespace)

        self.assertEqual(calls, [argparse.Namespace])
        self.assertEqual(result.update, "applied")
        if namespace is not None:
            self.assertIs(result, namespace)
        return result

    def test_custom_action_assigns_another_destination(self):
        default = object()
        namespace = argparse.Namespace(state=object())
        result = self.run_custom_action(
            lambda args: setattr(args, "state", default),
            default=default,
            namespace=namespace,
        )
        self.assertIs(result.state, default)

    def test_custom_action_mutates_dictionary(self):
        state = {"count": 0}
        result = self.run_custom_action(
            lambda args: args.state.update(count=1),
            default=state,
            namespace=argparse.Namespace(flag=20),
        )
        self.assertEqual(result.state, {"count": 1})
        self.assertIs(result.state, state)

    def test_custom_action_mutates_set(self):
        state = {"before"}
        result = self.run_custom_action(
            lambda args: args.state.add("after"),
            default=state,
            namespace=argparse.Namespace(flag=20),
        )
        self.assertEqual(result.state, {"before", "after"})
        self.assertIs(result.state, state)

    def test_custom_action_mutates_nested_list(self):
        state = [["before"]]
        result = self.run_custom_action(
            lambda args: args.state[0].append("after"),
            default=state,
            namespace=argparse.Namespace(flag=20),
        )
        self.assertEqual(result.state, [["before", "after"]])
        self.assertIs(result.state, state)

    def test_custom_action_writes_without_caller_namespace(self):
        def update(args):
            args.state["count"] += 1
            args.another = "written"

        result = self.run_custom_action(update, default={"count": 0})

        self.assertEqual(result.state, {"count": 1})
        self.assertEqual(result.another, "written")

    def test_custom_action_can_run_independent_subparser(self):
        def update(args):
            other, _ = self.make_parser(default=17)
            args.nested_flag = other.parse_args(["child"]).flag

        result = self.run_custom_action(update, namespace=argparse.Namespace(flag=20))

        self.assertEqual(result.nested_flag, 17)

    def test_omission_preserves_zero(self):
        parser, _ = self.make_parser()
        result = parser.parse_args(["child"], argparse.Namespace(flag=0))
        self.assertEqual(result.flag, 0)

    def test_omission_preserves_empty_string(self):
        parser, _ = self.make_parser(default="default", value_type=str)
        result = parser.parse_args(["child"], argparse.Namespace(flag=""))
        self.assertEqual(result.flag, "")

    def test_reused_namespace_keeps_first_explicit_value(self):
        parser, _ = self.make_parser()
        namespace = argparse.Namespace(flag=20)

        first, _ = parser.parse_known_args(["child", "--flag", "30"], namespace)
        self.assertEqual(first.flag, 30)
        second, _ = parser.parse_known_args(["child"], namespace)

        self.assertIs(second, namespace)
        self.assertEqual(second.flag, 30)

    def test_explicit_empty_string_overrides_caller(self):
        parser, _ = self.make_parser(default="default", value_type=str)
        result = parser.parse_args(
            ["child", "--flag", ""], argparse.Namespace(flag="caller"),
        )
        self.assertEqual(result.flag, "")

    def test_explicit_value_fills_missing_caller_destination(self):
        parser, _ = self.make_parser()
        explicit = parser.parse_args(["child", "--flag", "30"], argparse.Namespace())
        defaulted = parser.parse_args(["child"], argparse.Namespace())
        self.assertEqual(explicit.flag, 30)
        self.assertEqual(vars(defaulted)["flag"], 10)

    def test_parse_known_args_preserves_zero_with_extras(self):
        parser, _ = self.make_parser()
        result, extras = parser.parse_known_args(
            ["child", "--unknown"], argparse.Namespace(flag=0),
        )
        self.assertEqual(extras, ["--unknown"])
        self.assertEqual(result.flag, 0)

    def test_parse_known_args_preserves_empty_list_with_extras(self):
        parser, child = self.make_parser()
        child.add_argument("--items", action="append", default=["default"])
        items = []
        result, extras = parser.parse_known_args(
            ["child", "--unknown"], argparse.Namespace(items=items),
        )
        self.assertEqual(extras, ["--unknown"])
        self.assertIs(result.items, items)
