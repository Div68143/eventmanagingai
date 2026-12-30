import unittest, tempfile, re
from pathlib import Path
from app import app, init, one


class Flow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        app.config.update(TESTING=True, DATABASE=Path(self.temp.name) / "test.db")
        init()
        self.a = app.test_client()
        self.b = app.test_client()
        for client, name in [(self.a, "host"), (self.b, "guest")]:
            client.get("/login")
            self.post(
                client, "/login", mode="register", name=name, password="sample-only"
            )

    def post(self, c, path, **data):
        with c.session_transaction() as s:
            data["csrf"] = s["csrf"]
        return c.post(path, data=data, follow_redirects=True)

    def test_csrf(self):
        self.assertEqual(self.a.post("/logout").status_code, 403)

    def test_flow(self):
        a, b = self.a, self.b
        self.post(
            a,
            "/save",
            title="Fest",
            venue="Hall",
            starts="2099-04-01T12:00",
            capacity="1",
            details="details",
        )
        self.assertIn(b"Cancel RSVP", self.post(b, "/1/join").data)
        self.assertIn(b"full", self.post(a, "/1/join").data)
        self.assertEqual(self.post(b, "/1/remove").status_code, 403)
        self.assertIn(b"guest", a.get("/1/roster").data)
        self.post(b, "/1/leave")
        self.assertNotIn(b"guest", a.get("/1/roster").data)

    def test_interest_ranking(self):
        from recommend import recommend

        docs = [
            dict(title="Music", details="Piano practice"),
            dict(title="Workshop", details="Robotics and sensors"),
        ]
        self.assertEqual(recommend(docs, "robotics"), [docs[1]])
        self.assertEqual(recommend(docs, "paint"), [])
