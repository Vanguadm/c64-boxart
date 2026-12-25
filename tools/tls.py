"""TLS context that trusts the Windows certificate store.

Norton intercepts TLS on this workstation, so the system roots must be loaded
explicitly. Regenerate the bundle with any ads-scripts script that carries
_win_ca_bundle().

count_certificates() performs a quantity check only (counts BEGIN CERTIFICATE
markers). Parse validity is enforced separately by ssl_context(), which re-raises
bare ssl.SSLError as CABundleError if the bundle is malformed — ensuring that
certificate errors are loud and diagnosable, not silent TLS faults.
"""

import pathlib
import ssl

MIN_CERTIFICATES = 10


class CABundleError(RuntimeError):
    pass


def bundle_path() -> pathlib.Path:
    return pathlib.Path.home() / ".cache" / "vdm-ca" / "win_ca_bundle.pem"


def count_certificates(pem_text: str) -> int:
    return pem_text.count("-----BEGIN CERTIFICATE-----")


def ssl_context(bundle: pathlib.Path | None = None) -> ssl.SSLContext:
    path = bundle or bundle_path()
    if not path.exists():
        raise CABundleError(
            f"CA bundle missing at {path}. Regenerate it with an ads-scripts "
            "_win_ca_bundle() script before fetching."
        )
    text = path.read_text(encoding="utf-8", errors="replace")
    found = count_certificates(text)
    if found < MIN_CERTIFICATES:
        raise CABundleError(
            f"CA bundle at {path} holds only {found} certificates "
            f"(expected at least {MIN_CERTIFICATES}). The trust-store read "
            "partially failed; do not proceed -- TLS errors will look like "
            "network faults."
        )
    context = ssl.create_default_context()
    try:
        context.load_verify_locations(cafile=str(path))
    except ssl.SSLError as exc:
        raise CABundleError(
            f"CA bundle at {path} holds {found} certificate markers but "
            f"could not be parsed (OpenSSL error: {exc}). Regenerate it with "
            "an ads-scripts _win_ca_bundle() script before fetching."
        ) from exc
    return context
