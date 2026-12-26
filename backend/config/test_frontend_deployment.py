from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase, override_settings
from django.urls import resolve

from config.frontend import frontend_index


@override_settings(
    ROOT_URLCONF="config.production_urls",
    ALLOWED_HOSTS=["testserver"],
    DEBUG=False,
)
class FrontendDeploymentTests(SimpleTestCase):

    def setUp(self):
        super().setUp()

        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.dist = Path(directory.name)

        self.index = self.dist / "index.html"

        self.index.write_text(
            '<html><div id="root">ExchangeWise</div></html>',
            encoding="utf-8",
        )

        configuration = override_settings(
            FRONTEND_DIST_DIR=self.dist,
        )

        configuration.enable()
        self.addCleanup(configuration.disable)

    def test_root_serves_react_application(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="root"')
        self.assertIn(
            "text/html",
            response["Content-Type"],
        )

    def test_direct_navigation_to_existing_pages(self):
        routes = (
            "login",
            "exchange",
            "remittances",
            "treasury",
            "partners",
            "customers",
            "expenses",
            "journal",
            "reports",
            "users",
            "settings",
        )

        for route in routes:
            for suffix in ("", "/"):
                with self.subTest(route=route, suffix=suffix):
                    response = self.client.get(
                        f"/{route}{suffix}"
                    )

                    self.assertEqual(response.status_code, 200)
                    self.assertContains(response, "ExchangeWise")

    def test_index_is_not_cached(self):
        response = self.client.get("/")

        self.assertIn(
            "no-cache",
            response["Cache-Control"],
        )

        self.assertIn(
            "no-store",
            response["Cache-Control"],
        )

    def test_head_request_is_supported(self):
        response = self.client.head("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"")

    def test_post_request_is_not_supported(self):
        response = self.client.post("/")

        self.assertEqual(response.status_code, 405)

    def test_unknown_api_route_returns_not_found(self):
        response = self.client.get(
            "/api/nonexistent-deployment-endpoint/"
        )

        self.assertEqual(response.status_code, 404)

    def test_unknown_static_file_returns_not_found(self):
        response = self.client.get(
            "/static/frontend/nonexistent.js"
        )

        self.assertEqual(response.status_code, 404)

    def test_unknown_page_returns_not_found(self):
        response = self.client.get(
            "/nonexistent-deployment-page/"
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_route_is_preserved(self):
        match = resolve("/admin/")

        self.assertIsNot(match.func, frontend_index)

    def test_missing_frontend_returns_service_unavailable(self):
        self.index.unlink()

        response = self.client.get("/")

        self.assertEqual(response.status_code, 503)

        self.assertContains(
            response,
            "ExchangeWise frontend is unavailable.",
            status_code=503,
        )


    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_SSL_HOST="127.0.0.1:8443",
        SECURE_REDIRECT_EXEMPT=[r"^_deployment/health/$"],
    )
    def test_http_login_redirects_to_https(self):

        response = self.client.get("/login")

        self.assertEqual(response.status_code, 301)

        self.assertEqual(
            response["Location"],
            "https://127.0.0.1:8443/login",
        )


    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_SSL_HOST="127.0.0.1:8443",
        SECURE_REDIRECT_EXEMPT=[r"^_deployment/health/$"],
    )
    def test_health_endpoint_remains_available(self):

        response = self.client.get("/_deployment/health/")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.content, b"OK")


    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_SSL_HOST="127.0.0.1:8443",
    )
    def test_secure_login_serves_frontend(self):

        response = self.client.get("/login", secure=True)

        self.assertEqual(response.status_code, 200)

        self.assertContains(response, "ExchangeWise")
