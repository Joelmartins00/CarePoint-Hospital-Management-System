import unittest

from app import create_app


class HospitalManagementSystemTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.client = cls.app.test_client()

    def test_dashboard_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_patients_page_loads(self):
        response = self.client.get("/patients")
        self.assertEqual(response.status_code, 200)

    def test_doctors_page_loads(self):
        response = self.client.get("/doctors")
        self.assertEqual(response.status_code, 200)

    def test_appointments_page_loads(self):
        response = self.client.get("/appointments")
        self.assertEqual(response.status_code, 200)

    def test_prescriptions_page_loads(self):
        response = self.client.get("/prescriptions")
        self.assertEqual(response.status_code, 200)

    def test_billing_page_loads(self):
        response = self.client.get("/invoices")
        self.assertEqual(response.status_code, 200)

    def test_reports_page_loads(self):
        response = self.client.get("/reports")
        self.assertEqual(response.status_code, 200)

    def test_csv_export(self):
        response = self.client.get("/reports/export")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")
        self.assertIn(
            "carepoint_hospital_report.csv",
            response.headers["Content-Disposition"]
        )


if __name__ == "__main__":
    unittest.main()