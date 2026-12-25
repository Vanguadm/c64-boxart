import pathlib
import ssl
import subprocess
import tempfile
import unittest

from tools import tls

_CERT = "-----BEGIN CERTIFICATE-----\nQUJD\n-----END CERTIFICATE-----\n"


class TestCountCertificates(unittest.TestCase):
    def test_counts_each_certificate(self):
        self.assertEqual(tls.count_certificates(_CERT * 12), 12)

    def test_empty_bundle_counts_zero(self):
        self.assertEqual(tls.count_certificates(""), 0)


class TestBundlePath(unittest.TestCase):
    def test_points_at_the_shared_cache_location(self):
        expected = pathlib.Path.home() / ".cache" / "vdm-ca" / "win_ca_bundle.pem"
        self.assertEqual(tls.bundle_path(), expected)


class TestSslContext(unittest.TestCase):
    def test_raises_when_bundle_is_too_small(self):
        # A bundle under 10 certs means the trust-store read partially failed.
        # ads-scripts learned this the hard way: swallowing the error produced a
        # certifi-only bundle whose TLS failures looked like network faults.
        thin = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory())) / "thin.pem"
        thin.write_text(_CERT * 3, encoding="utf-8")
        with self.assertRaises(tls.CABundleError):
            tls.ssl_context(bundle=thin)

    def test_missing_bundle_raises_rather_than_silently_defaulting(self):
        missing = pathlib.Path("does-not-exist-anywhere.pem")
        with self.assertRaises(tls.CABundleError):
            tls.ssl_context(bundle=missing)

    def test_returns_context_for_a_valid_bundle(self):
        # Test the success path: a valid bundle with 10+ certs should return
        # a usable SSLContext. This exercises the entire happy path.
        tmpdir = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        cert_path = tmpdir / "cert.pem"

        # Generate a real self-signed certificate using openssl.
        try:
            subprocess.run(
                [
                    "openssl", "req", "-x509", "-newkey", "rsa:2048",
                    "-keyout", str(tmpdir / "key.pem"),
                    "-out", str(cert_path),
                    "-days", "1",
                    "-nodes",
                    "-subj", "/CN=test"
                ],
                check=True,
                capture_output=True,
                timeout=10
            )
        except FileNotFoundError:
            raise unittest.SkipTest("openssl not available")
        except subprocess.TimeoutExpired:
            raise unittest.SkipTest("openssl timeout")

        # Read the certificate and replicate it 10+ times to pass the count gate.
        cert_pem = cert_path.read_text(encoding="utf-8")
        bundle_path = tmpdir / "bundle.pem"
        bundle_path.write_text(cert_pem * 12, encoding="utf-8")

        # Call ssl_context and verify it returns a usable context.
        context = tls.ssl_context(bundle=bundle_path)
        self.assertIsInstance(context, ssl.SSLContext)
        self.assertGreater(context.cert_store_stats()["x509_ca"], 0)

    def test_corrupt_bundle_raises_cabundleerror(self):
        # A file with 10+ certificate markers but corrupt content should raise
        # CABundleError, not ssl.SSLError, so callers catching tls.CABundleError
        # will catch it and get a diagnostic message.
        tmpdir = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        corrupt = tmpdir / "corrupt.pem"

        # Write 12 markers wrapping non-DER garbage.
        corrupt_text = ""
        for i in range(12):
            corrupt_text += "-----BEGIN CERTIFICATE-----\n"
            corrupt_text += "THIS_IS_NOT_VALID_BASE64_OR_DER!\n"
            corrupt_text += "-----END CERTIFICATE-----\n"

        corrupt.write_text(corrupt_text, encoding="utf-8")

        # Should raise CABundleError, not ssl.SSLError.
        with self.assertRaises(tls.CABundleError):
            tls.ssl_context(bundle=corrupt)


if __name__ == "__main__":
    unittest.main()
