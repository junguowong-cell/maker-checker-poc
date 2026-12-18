"""Controller and business-rule tests; only repository/database are mocked."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime
from unittest import TestCase
from unittest.mock import patch

from app import app
from fastapi.testclient import TestClient
import repository

MAKER = {"X-User-Role": "MAKER"}
CHECKER = {"X-User-Role": "CHECKER"}
URL = "/api/v1/applications"
FORM = {"application_name": "Access request", "applicant_name": "Alex",
        "description": "Request reporting access."}


class WorkflowTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.records = {}
        self.writes = 0
        self.locked = []

        @contextmanager
        def transaction():
            yield None

        def create(cursor, number, fields, status, role):
            self.writes += 1
            i = len(self.records) + 1
            self.records[i] = dict(fields, id=i, application_number=number, status=status,
                                   created_by=role, updated_by=role, created_date=datetime(2026, 1, 1))
            return deepcopy(self.records[i])

        def get(cursor, application_id, lock=False):
            if lock:
                self.locked.append(application_id)
            return deepcopy(self.records.get(application_id))

        def update(cursor, application_id, fields, status, role):
            self.writes += 1
            self.records[application_id].update(fields, status=status, updated_by=role)
            return deepcopy(self.records[application_id])

        def approve(cursor, application_id, role):
            self.writes += 1
            self.records[application_id].update(status="CLOSED", approved_by=role, updated_by=role)
            return deepcopy(self.records[application_id])

        mocks = patch.multiple(repository, transaction=transaction,
                               create_application=create, get_application=get,
                               update_draft=update, approve_application=approve,
                               list_applications=lambda cursor: list(self.records.values()))
        mocks.start()
        self.addCleanup(mocks.stop)

    def create(self, data=None):
        return self.client.post(URL, json={} if data is None else data, headers=MAKER)

    def test_full_workflow(self):
        result = self.create()
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()["status"], "DRAFT")
        self.assertEqual(result.json()["created_date"], "2026-01-01T00:00:00+00:00")
        path = URL + "/1"
        self.assertEqual(self.client.get(path, headers=MAKER).json()["application_name"], "")
        edited = self.client.put(path, json=FORM, headers=MAKER)
        self.assertEqual(edited.json()["id"], 1)
        self.assertEqual(len(self.records), 1)
        submitted = self.client.post(path + "/submit", headers=MAKER)
        self.assertEqual(submitted.json()["status"], "PENDING_CHECKER")
        self.assertEqual(self.client.get(path, headers=CHECKER).json()["description"], FORM["description"])
        approved = self.client.post(path + "/approve", headers=CHECKER)
        self.assertEqual(approved.json()["status"], "CLOSED")
        self.assertEqual(self.client.get(URL, headers=MAKER).json()[0]["status"], "CLOSED")
        self.assertEqual(self.locked, [1, 1, 1])

    def test_direct_submit(self):
        result = self.create(dict(FORM, status="PENDING_CHECKER"))
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()["status"], "PENDING_CHECKER")

    def test_atomic_form_submit(self):
        self.create()
        result = self.client.post(URL + "/1/submit", json=FORM, headers=MAKER)
        self.assertEqual(result.json()["status"], "PENDING_CHECKER")
        self.assertEqual(result.json()["application_name"], FORM["application_name"])
        self.assertEqual(self.writes, 2)

    def test_reject_no_write(self):
        self.create(dict(FORM, status="PENDING_CHECKER"))
        before = deepcopy(self.records)
        writes = self.writes
        result = self.client.post(URL + "/1/reject", headers=CHECKER)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["application"]["status"], "PENDING_CHECKER")
        self.assertEqual(before, self.records)
        self.assertEqual(writes, self.writes)

    def test_roles(self):
        self.create()
        self.assertEqual(self.client.get(URL).status_code, 403)
        self.assertEqual(self.client.get(URL, headers={"X-User-Role": "ADMIN"}).status_code, 403)
        self.assertEqual(self.client.post(URL, json=FORM, headers=CHECKER).status_code, 403)
        self.assertEqual(self.client.get(URL + "/1", headers=CHECKER).status_code, 403)
        self.assertEqual(self.client.put(URL + "/1", json=FORM, headers=CHECKER).status_code, 403)
        self.assertEqual(self.client.post(URL + "/1/submit", headers=CHECKER).status_code, 403)
        self.assertEqual(self.client.post(URL + "/1/approve", headers=MAKER).status_code, 403)
        self.assertEqual(self.client.post(URL + "/1/reject", headers=MAKER).status_code, 403)
        self.assertEqual(self.writes, 1)

    def test_state_conflicts(self):
        self.create()
        path = URL + "/1"
        self.assertEqual(self.client.post(path + "/approve", headers=CHECKER).status_code, 409)
        self.assertEqual(self.client.post(path + "/reject", headers=CHECKER).status_code, 409)
        self.client.post(path + "/submit", json=FORM, headers=MAKER)
        self.assertEqual(self.client.put(path, json=FORM, headers=MAKER).status_code, 409)
        self.assertEqual(self.client.post(path + "/submit", headers=MAKER).status_code, 409)
        self.client.post(path + "/approve", headers=CHECKER)
        self.assertEqual(self.client.post(path + "/approve", headers=CHECKER).status_code, 409)
        self.assertEqual(self.client.post(path + "/reject", headers=CHECKER).status_code, 409)
        self.assertEqual(self.writes, 3)

    def test_validation(self):
        for data in ({"status": "CLOSED"}, {"status": "PENDING_CHECKER"},
                     {"application_name": 1}, {"description": "a" * 4001},
                     dict(FORM, applicant_name="   ", status="PENDING_CHECKER"), []):
            with self.subTest(data=str(data)[:80]):
                self.assertEqual(self.create(data).status_code, 400)
        self.assertEqual(self.writes, 0)
        self.create()
        self.assertEqual(self.client.post(URL + "/1/submit", headers=MAKER).status_code, 400)
        self.assertEqual(self.records[1]["status"], "DRAFT")

    def test_http_errors(self):
        self.assertEqual(self.client.get(URL + "/999", headers=MAKER).status_code, 404)
        self.assertEqual(self.client.post(URL + "/999/approve", headers=CHECKER).status_code, 404)
        self.assertEqual(self.client.post(URL, content="bad", headers=MAKER).status_code, 415)
        self.assertEqual(self.client.post(URL, content="{", headers={**MAKER, "Content-Type": "application/json"}).status_code, 400)
