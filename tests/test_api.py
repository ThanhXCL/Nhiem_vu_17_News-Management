import io
import os
import secrets
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

TEMP = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite:///{Path(TEMP.name) / 'test.db'}"
os.environ["UPLOAD_DIR"] = str(Path(TEMP.name) / "uploads")
os.environ["JWT_SECRET_KEY"] = secrets.token_hex(48)

from app.core.security import hash_password
from app.database.connection import Base, SessionLocal, engine
from app.main import app
from app.models import Category, User


def tearDownModule():
    engine.dispose()
    TEMP.cleanup()


class NewsApiTest(unittest.TestCase):
    def setUp(self):
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        self.client = TestClient(app)
        with SessionLocal.begin() as db:
            db.add(Category(name="Công nghệ"))
            db.add(User(username="quantri", email="admin@example.com",
                        password_hash=hash_password("admin-demo-password"), role="admin"))
        self.admin = self.login("quantri", "admin-demo-password")

    def login(self, username, password):
        result = self.client.post("/api/auth/login", json={"username": username, "password": password})
        self.assertEqual(result.status_code, 200, result.text)
        return {"Authorization": "Bearer " + result.json()["access_token"]}

    def create_news(self, title="Tin Alpha", status="draft", **kwargs):
        data = {"title": title, "content": "Nội dung kiểm thử quản lý tin tức.",
                "category_id": 1, "status": status, **kwargs}
        response = self.client.post("/api/news/", json=data, headers=self.admin)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def upload_image(self):
        buffer = io.BytesIO()
        Image.new("RGB", (8, 8), "red").save(buffer, format="PNG")
        result = self.client.post(
            "/api/files/upload", files={"file": ("thumb.png", buffer.getvalue(), "image/png")},
            headers=self.admin,
        )
        self.assertEqual(result.status_code, 201, result.text)
        return result.json()["data"]

    def test_register_login_and_admin_permissions(self):
        account = {"username": "ban-doc", "email": "reader@example.com", "password": "reader-pass"}
        created = self.client.post("/api/auth/register", json=account)
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["role"], "user")
        self.assertNotIn("password_hash", created.json())
        self.assertEqual(self.client.post("/api/auth/register", json=account).status_code, 409)
        guest = self.login(account["email"], account["password"])
        self.assertEqual(self.client.get("/api/auth/me", headers=guest).status_code, 200)
        self.assertEqual(self.client.get("/api/news/admin/search", headers=guest).status_code, 403)
        self.assertEqual(self.client.get("/api/news/admin/search").status_code, 401)

    def test_public_admin_search_and_crud(self):
        hidden = self.create_news("Tin Alpha")
        visible = self.create_news("Tin Bravo", status="published")
        self.assertEqual(self.client.get(f"/api/news/{hidden['id']}").status_code, 404)
        public = self.client.get("/api/news/search", params={"keyword": "Tin", "category_id": 1})
        self.assertEqual([row["id"] for row in public.json()], [visible["id"]])
        private = self.client.get(
            "/api/news/admin/search", params={"keyword": "Tin", "sort_by": "title", "order": "asc"},
            headers=self.admin,
        )
        self.assertEqual([row["id"] for row in private.json()], [hidden["id"], visible["id"]])
        drafts = self.client.get("/api/news/admin/search", params={"status": "draft"}, headers=self.admin)
        self.assertEqual([row["id"] for row in drafts.json()], [hidden["id"]])
        self.assertEqual(self.client.get("/api/news/search?sort_by=other").status_code, 422)

        path = f"/api/news/{hidden['id']}"
        self.assertEqual(self.client.put(path, headers=self.admin, json={"title": None}).status_code, 422)
        published = self.client.put(path, headers=self.admin, json={"status": "published"})
        self.assertEqual(published.status_code, 200, published.text)
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.delete(path, headers=self.admin).status_code, 200)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_upload_public_image_and_safe_delete(self):
        bad = self.client.post("/api/files/upload", files={"file": ("bad.png", b"html", "image/png")},
                               headers=self.admin)
        self.assertEqual(bad.status_code, 400)
        image = self.upload_image()
        self.assertNotIn("file_path", image)
        path = f"/api/files/{image['id']}"
        self.assertEqual(self.client.get(path).status_code, 404)
        news = self.create_news(status="published", thumbnail_file_id=image["id"])
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "image/png")
        self.assertEqual(self.client.delete(path, headers=self.admin).status_code, 409)
        detach = self.client.put(f"/api/news/{news['id']}", headers=self.admin, json={"thumbnail_file_id": None})
        self.assertEqual(detach.status_code, 200, detach.text)
        self.assertEqual(self.client.delete(path, headers=self.admin).status_code, 200)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertFalse((Path(TEMP.name) / "uploads" / image["stored_name"]).exists())


if __name__ == "__main__":
    unittest.main()
