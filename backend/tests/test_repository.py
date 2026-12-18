from contextlib import contextmanager
from unittest import TestCase
from unittest.mock import MagicMock, patch

import repository


class RepositoryTests(TestCase):
    def setUp(self):
        self.conn = MagicMock()
        self.cursor = self.conn.cursor.return_value

    def connection(self):
        @contextmanager
        def context():
            yield self.conn
        return context()

    def test_transaction_commit_and_close(self):
        with patch.object(repository, "connection", self.connection):
            with repository.transaction() as cursor:
                self.assertIs(cursor, self.cursor)
        self.conn.commit.assert_called_once()
        self.conn.rollback.assert_not_called()
        self.cursor.close.assert_called_once()

    def test_transaction_rollback_and_close(self):
        with patch.object(repository, "connection", self.connection):
            with self.assertRaises(RuntimeError):
                with repository.transaction():
                    raise RuntimeError("test")
        self.conn.rollback.assert_called_once()
        self.conn.commit.assert_not_called()
        self.cursor.close.assert_called_once()

    def test_locking_read(self):
        repository.get_application(self.cursor, 123, lock=True)
        sql, params = self.cursor.execute.call_args.args
        self.assertIn("FOR UPDATE", sql)
        self.assertEqual(params, (123,))

    def test_parameterized_draft_update(self):
        payload = {"application_name": "x' OR 1=1 --", "applicant_name": "A", "description": "B"}
        repository.update_draft(self.cursor, 12, payload, "PENDING_CHECKER", "MAKER")
        sql, params = self.cursor.execute.call_args_list[0].args
        self.assertNotIn(payload["application_name"], sql)
        self.assertIn(payload["application_name"], params)
        self.assertIn("AND status = 'DRAFT'", sql)

    def test_approval_guard(self):
        repository.approve_application(self.cursor, 12, "CHECKER")
        sql, params = self.cursor.execute.call_args_list[0].args
        self.assertIn("AND status = 'PENDING_CHECKER'", sql)
        self.assertEqual(params, ("CHECKER", "CHECKER", 12))
