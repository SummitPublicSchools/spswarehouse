"""
pyOpenSSL 24.3+ removed crypto.sign(), which oauth2client uses by default when
pyOpenSSL is installed. Use oauth2client's pure-Python RSA signer instead.

PyDrive2 1.21 caps pyOpenSSL at 24.2.1 to avoid this, but it also caps
cryptography below 44, which Airflow 3 cannot use, so spswarehouse allows
older PyDrive2 releases and patches the signer here. Import this module before
creating oauth2client credentials.
"""
from oauth2client import crypt
from oauth2client._pure_python_crypt import RsaSigner

crypt.Signer = RsaSigner
