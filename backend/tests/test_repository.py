from unittest import TestCase
from unittest.mock import MagicMock, patch

import repository


class RepositoryTests(TestCase):
    def setUp(self):
        self.conn = MagicMock()
        self.conn.execute.return_value.mappings.return_value.first.return_value = None

    def test_transaction_success(self):
        with patch.object(repository, "engine") as engine:
            context = engine.begin.return_value
            context.__enter__.return_value = self.conn
            with repository.transaction() as conn:
                self.assertIs(conn, self.conn)
            context.__exit__.assert_called_once_with(None, None, None)

    def test_transaction_failure(self):
        with patch.object(repository, "engine") as engine:
            context = engine.begin.return_value
            context.__exit__.return_value = False
            with self.assertRaises(RuntimeError):
                with repository.transaction():
                    raise RuntimeError("test")
            self.assertIs(context.__exit__.call_args.args[0], RuntimeError)

    def test_locking_read(self):
        repository.get_application(self.conn, 123, lock=True)
        sql, params = self.conn.execute.call_args.args
        self.assertIn("FOR UPDATE", str(sql))
        self.assertEqual(params, {"id": 123})

    def test_parameterized_draft_update(self):
        payload = {"application_name": "x' OR 1=1 --", "applicant_name": "A", "description": "B"}
        repository.update_draft(self.conn, 12, payload, "PENDING_CHECKER", "MAKER")
        sql, params = self.conn.execute.call_args_list[0].args
        self.assertNotIn(payload["application_name"], str(sql))
        self.assertEqual(params["application_name"], payload["application_name"])
        self.assertIn("AND status = 'DRAFT'", str(sql))

    def test_approval_guard(self):
        repository.approve_application(self.conn, 12, "CHECKER")
        sql, params = self.conn.execute.call_args_list[0].args
        self.assertIn("AND status = 'PENDING_CHECKER'", str(sql))
        self.assertEqual(params, {"role": "CHECKER", "id": 12})
